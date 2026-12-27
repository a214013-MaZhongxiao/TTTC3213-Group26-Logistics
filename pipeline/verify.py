"""Show what the dashboard can read, and test the limits of that role."""
import os
import psycopg2


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    with psycopg2.connect('') as db, db.cursor() as c:
        c.execute("""select count(*), count(embedding), min(vector_dims(embedding)),
                     max(vector_dims(embedding)) from silver.tagged_reviews""")
        coverage = c.fetchone()
        require(coverage == (42687,42687,384,384), 'Incomplete vector coverage')
        print('g26_load  | Silver  |', coverage[0], 'review vectors of length', coverage[2])
    with psycopg2.connect('',user='g26_read',password=os.environ['REPORT_PASS']) as db, db.cursor() as c:
        c.execute("""select tablename from pg_tables where schemaname='gold' order by 1""")
        names = [n for n, in c]
        print('g26_read  | Gold    |', ', '.join(names))
        c.execute("""select delivery_group,count(*),count(order_score),round(avg(order_score)::numeric,4)
                     from gold.fact_delivery where delay_days is not null group by 1 order by 1""")
        print('Group             Orders    Rated    Mean score')
        rows = c.fetchall()
        for group,n,rated,score in rows:
            print(f'{group:15}{n:9,}{rated:9,}{score:12}')
        require([(g,n,r,float(s)) for g,n,r,s in rows]==[
            ('late',6534,6381,2.2718),('on_time',89936,89443,4.2906)],'Gold totals changed')
        c.execute("""select count(*) filter(where manual=predicted), count(*),
                     count(*) filter(where predicted and not manual),
                     count(*) filter(where manual and not predicted)
                     from gold.label_check""")
        matches,total,fp,fn = c.fetchone()
        require(total==30 and matches+fp+fn==30,'Incomplete label comparison')
        print(f'Binary agreement {matches}/{total} | FP {fp} | FN {fn}')
        c.execute("""select topic, count(*) from gold.fact_review group by 1 order by 2 desc""")
        for tag,n in c:
            print(f'{tag:28}{n:6,}')
        c.execute("""select has_table_privilege('gold.fact_delivery','INSERT,DELETE,UPDATE,TRUNCATE'),
                            has_schema_privilege('gold','CREATE')""")
        require(c.fetchone()==(False,False),'Unexpected Gold write access')
        try:
            c.execute('select review_text from silver.review_text limit 0')
        except psycopg2.errors.InsufficientPrivilege:
            db.rollback()
            print('g26_read  | Silver read denied. Gold read allowed. Gold write denied.')
        else:
            raise RuntimeError('Reader can see Silver')
if __name__ == '__main__':
    main()
