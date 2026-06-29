import os, time, shutil
from icrawler.builtin import BaiduImageCrawler
import pymysql

DB = dict(host='localhost', port=3306, user='root', password='888888', database='travel_recommend')
SAVE = r'D:/sp/backend/static/images/spots'
SAVE = SAVE.replace('/sp/', '/' + chr(36719) + chr(20214) + chr(35774) + chr(35745) + chr(24037) + chr(31243) + chr(65288) + chr(21518) + chr(31471) + chr(65289) + '/')
PRE = '/api/v1/static/images/spots/'

def main():
    conn = pymysql.connect(**DB, charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor)
    c = conn.cursor()
    c.execute('SELECT id, name, image_url FROM spots ORDER BY heat_score DESC, rating DESC')
    spots = c.fetchall()
    print(f'Total: {len(spots)} spots')
    need = [s for s in spots if not (s["image_url"] or "").startswith(PRE)]
    print(f'Need download: {len(need)}')
    os.makedirs(SAVE, exist_ok=True)
    ok, fail = 0, 0
    for i, s in enumerate(need):
        sid, nm = s['id'], s['name']
        print(f'[{i+1}/{len(need)}] {nm} (id={sid})')
        tmp = os.path.join(SAVE, '_tmp_' + str(sid))
        try:
            if os.path.exists(tmp): shutil.rmtree(tmp)
            BaiduImageCrawler(storage={'root_dir': tmp}).crawl(keyword=nm, max_num=5)
            files = [os.path.join(r,f) for r,_,fs in os.walk(tmp) for f in fs if os.path.getsize(os.path.join(r,f)) > 2048]
            files.sort(key=os.path.getsize, reverse=True)
            if files:
                ext = os.path.splitext(files[0])[1]
                new = f'{sid}_{nm}{ext}'
                dest = os.path.join(SAVE, new)
                shutil.copy2(files[0], dest)
                c.execute('UPDATE spots SET image_url=%s WHERE id=%s', (PRE + new, sid))
                conn.commit()
                print(f'  OK: {new} ({os.path.getsize(dest)//1024}KB)')
                ok += 1
            else:
                print(f'  No valid images downloaded')
                fail += 1
            if os.path.exists(tmp): shutil.rmtree(tmp)
        except Exception as e:
            print(f'  Error: {e}')
            fail += 1
            try:
                if os.path.exists(tmp): shutil.rmtree(tmp)
            except: pass
        time.sleep(2)
    print(f'Done: {ok} OK, {fail} Fail')
    c.close(); conn.close()

if __name__ == '__main__':
    main()
