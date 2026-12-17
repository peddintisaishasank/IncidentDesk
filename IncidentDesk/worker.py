"""Process queued incidents with a renewable-by-reclaim timeout."""
import time, uuid, logging
import agent as a

def once():
    now=int(time.time())
    claim=uuid.uuid4().hex
    with a.database() as q:
        job=q("""UPDATE jobs SET lease=?,owner=?,attempts=attempts+1
            WHERE id=(SELECT id FROM jobs WHERE bank=? AND lease<? AND attempts<3 ORDER BY lease,id LIMIT 1)
            AND lease<? RETURNING id""",(now+600,claim,a.BANK,now,now)).fetchone()
        if not job:
            return False
        i=job[0]
        log,category,priority=q("SELECT log,category,priority FROM incidents WHERE id=?",(i,)).fetchone()
    a.process(i,log,category,priority,claim)
    return True

def run():
    while True:
        try:
            if not once():
                time.sleep(1)
        except Exception as exc:
            logging.error("Queue processing error %s",type(exc).__name__)
            time.sleep(3)

if __name__=="__main__":
    run()
