"""Compare model tags with the 30 blind decisions supplied by the project lead."""
import hashlib
import json
from pathlib import Path
import psycopg2
from psycopg2.extras import execute_values

# Original responses, recorded before calculating model agreement. See docs/evaluation.md.
POSITIVE = {2,6,7,8,13,14,21,27,29}

def sample_key(text):
    return hashlib.sha256(('group26|'+text).encode()).hexdigest()

def main():
    with psycopg2.connect('') as db, db.cursor() as c:
        c.execute('select distinct review_text,topic from silver.tagged_reviews')
        sample=sorted(c.fetchall(),key=lambda r:sample_key(r[0]))[:30]
        rows=[(i,sample_key(t),i in POSITIVE,tag=='Late or not received',tag)
              for i,(t,tag) in enumerate(sample,1)]
        expected=json.loads(Path('docs/sample_ids.json').read_text())
        if [r[1] for r in rows]!=expected:
            raise ValueError('Evaluation sample changed')
        c.execute('''create table if not exists silver.validation(
            sample_no int primary key, text_hash text, manual bool, predicted bool, topic text)''')
        c.execute('truncate silver.validation')
        execute_values(c,'insert into silver.validation values %s',rows)
        hits=sum(x[2]==x[3] for x in rows)
        print(f'Agreement {hits}/{len(rows)}. Review disagreements:',[r[0] for r in rows if r[2]!=r[3]])
if __name__ == '__main__':
    main()
