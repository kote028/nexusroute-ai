"""Barrier ensures the requested number of users exists before dispatch."""
import os
import gevent
from gevent.event import Event
from locust import HttpUser, task, events

ready = Event()
finished = 0

@events.spawning_complete.add_listener
def spawned(user_count, **kwargs):
    if user_count == int(os.environ['NEXUS_LOAD_USERS']):
        ready.set()

class InferenceUser(HttpUser):
    @task
    def burst(self):
        global finished
        ready.wait()
        for _ in range(int(os.environ['NEXUS_LOAD_REPEATS'])):
            with self.client.post('/v1/chat/completions', headers={'Authorization':'Bearer load-key'}, json={'messages':[{'role':'user','content':'17+25'}],'max_tokens':8}, timeout=30, catch_response=True) as r:
                if r.status_code != 200:
                    r.failure(f'HTTP {r.status_code}')
                elif r.json()['choices'][0]['message']['content'] != '42':
                    r.failure('Incorrect mock answer')
        finished += 1
        if finished == int(os.environ['NEXUS_LOAD_USERS']):
            gevent.spawn_later(.05, self.environment.runner.quit)
        gevent.sleep(120)

@events.quitting.add_listener
def save_final(environment, **kwargs):
    import json
    from pathlib import Path
    stats=environment.stats.total
    Path(os.environ['NEXUS_FINAL_STATS']).write_text(json.dumps({'Request Count':stats.num_requests,'Failure Count':stats.num_failures,'95%':stats.get_response_time_percentile(.95),'99%':stats.get_response_time_percentile(.99),'Requests/s':stats.total_rps}))
