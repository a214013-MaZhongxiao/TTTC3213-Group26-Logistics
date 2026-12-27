"""Encode each review and assign the closest Portuguese topic by cosine similarity."""
import hashlib
import json
import os
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
import psycopg2
from psycopg2.extras import execute_values
from .ingest import fetch, sha256

MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
FILE = 'onnx/model_quint8_avx2.onnx'
CACHE = Path('data/model')
TOPICS = {
    'Late or not received': [
        'Meu pedido ainda não chegou. Está atrasado.',
        'A entrega demorou muito e passou do prazo.',
        'Não recebi o produto até agora.', 'A transportadora atrasou a entrega.'],
    'On time or early': [
        'O pedido chegou antes do prazo previsto.',
        'A entrega foi rápida e dentro do prazo.', 'Recebi o produto na data combinada.'],
    'Wrong or missing item': [
        'Recebi um produto diferente do que comprei.', 'Faltou uma peça no pedido.',
        'O pedido veio incompleto, veio a cor errada.'],
    'Packaging or damage': [
        'A caixa chegou aberta, amassada e o produto quebrado.',
        'Veio muito bem embalado.', 'A embalagem estava danificada.'],
    'Service or returns': [
        'Quero devolver o produto e receber meu dinheiro de volta.',
        'O vendedor não responde e o atendimento é ruim.', 'Gostei do atendimento da loja.'],
    'Product or general': [
        'Gostei da qualidade do produto, muito bom!', 'Recomendo a compra. Excelente!',
        'Produto de má qualidade, não gostei.', 'Tudo certo. Era o que eu queria.'],
}

def model_files():
    CACHE.mkdir(parents=True,exist_ok=True)
    paths = []
    for key, limit in [('tokenizer.json',30000000),(FILE,200000000)]:
        dest = CACHE/Path(key).name
        if not dest.exists():
            print('Downloading',key,flush=True)
            fetch(f'https://huggingface.co/{MODEL}/resolve/main/{key}?download=true',dest,limit)
        paths.append(dest)
    return paths

def encode(texts, tok, session):
    batch = tok.encode_batch(texts)
    ids = np.asarray([x.ids for x in batch],dtype=np.int64)
    mask = np.asarray([x.attention_mask for x in batch],dtype=np.int64)
    inputs = {'input_ids':ids,'attention_mask':mask,'token_type_ids':np.zeros_like(ids)}
    output = session.run(None,{i.name:inputs[i.name] for i in session.get_inputs()})[0]
    if output.ndim == 3:
        output = (output * mask[:,:,None].astype('float32')).sum(1) / mask.sum(1,keepdims=True)
    norms = np.linalg.norm(output,axis=1,keepdims=True)
    if not np.isfinite(norms).all() or (norms<=0).any() or output.shape[1]!=384:
        raise ValueError('Invalid embedding')
    return (output/norms).astype('float32')

def literal(v):
    return '['+','.join('%.8g'%x for x in v)+']'

def main():
    tokenizer_file, weights = model_files()
    revision = sha256(weights)+sha256(tokenizer_file)
    tok=Tokenizer.from_file(str(tokenizer_file))
    tok.enable_padding(pad_id=tok.token_to_id('<pad>') or 0,pad_token='<pad>')
    tok.enable_truncation(max_length=128)
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=2
    opt.inter_op_num_threads=1
    sess=ort.InferenceSession(str(weights),sess_options=opt,providers=['CPUExecutionProvider'])
    with psycopg2.connect('') as db, db.cursor() as c:
        c.execute('select review_key,review_text from silver.review_text order by review_key')
        reviews=c.fetchall()
        by_text={text:hashlib.sha256((revision+text).encode()).hexdigest() for _,text in reviews}
        c.execute('select content_id from silver.embeddings')
        present={key for key, in c}
        pending=sorted([t for t in by_text if by_text[t] not in present],key=lambda x:(len(x),x))
        print(f'{len(reviews)} rows, {len(by_text)} unique, {len(pending)} to encode')
        for i in range(0,len(pending),48):
            subset=pending[i:i+48]
            vectors=encode(subset,tok,sess)
            execute_values(c,'insert into silver.embeddings values %s on conflict do nothing',
                           [(by_text[t],literal(v)) for t,v in zip(subset,vectors)])
            if i%960==0:
                db.commit()
                print('Encoded',min(i+48,len(pending)),flush=True)
        db.commit()
        c.execute('create temporary table mapping(review_key text primary key, content_id text)')
        execute_values(c,'insert into mapping values %s',[(k,by_text[t]) for k,t in reviews],page_size=2000)
        c.execute('create temporary table topics(topic text, centroid vector(384))')
        for name,examples in TOPICS.items():
            center=encode(examples,tok,sess).mean(axis=0)
            c.execute('insert into topics values (%s,%s)',(name,literal(center)))
        c.execute('truncate silver.tagged_reviews')
        c.execute('''insert into silver.tagged_reviews
            select r.*, e.embedding, (select topic from topics
              order by centroid <=> e.embedding, topic limit 1)
            from silver.review_text r join mapping m using(review_key)
            join silver.embeddings e using(content_id)''')
        if c.rowcount != len(reviews) or not reviews:
            raise ValueError('Some reviews have no embedding')
        c.execute('select topic,count(*) from silver.tagged_reviews group by 1 order by 2 desc')
        print('Full table',c.fetchall())
        Path('data/model_info.json').write_text(json.dumps(dict(model=MODEL,file=FILE,
            revision=revision,rows=len(reviews),unique=len(by_text),computed=len(pending)),indent=2))

if __name__ == '__main__':
    main()
