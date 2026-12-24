from datetime import datetime
import sys
sys.path.insert(0,"custom_components/family_rewards")
from ledger import initial, apply, status, select_people

d=initial()
now=datetime.now()
select_people(d,['a','b'])
def run(admin=True,**kw):
    return apply(d,kw,now,"test",admin)
for kind in ['task','reward']:
    run(op="save",kind=kind,title=kind,points=4,kids=['a'],all_people=kind=='task',cycle='Tag',shared=False)
task,reward=d['items']
run(False,op='check',id=task,kid='a')
rid=run(False,op='request',id=reward,kid='a')
d['kids']['a']='#223344'
select_people(d,['c','b'])
assert d['items'][task]['kids']==['c','b']
assert d['items'][reward]['kids']==['a']
run(False,op='check',id=task,kid='c')
for key in ['a','c']:
    try:
        run(False,op='request',id=reward,kid=key)
    except ValueError:
        pass
    else:
        raise AssertionError
select_people(d,['b','a'])
assert d['kids']['a']=='#223344'
assert status(d,now.date())['balance']['a']==4
assert status(d,now.date())['free']['a']==0
run(op='approve',id=rid)
assert status(d,now.date())['balance']['a']==0
print("OK")

# Rolling calendar days across a year boundary.
d=initial()
select_people(d,['a','b'])
now=datetime(2026,12,31,23,59)
spec=dict(op='save',kind='task',title='Intervall',points=2,kids=['a','b'],cycle='Alle X Tage',shared=False)
def rejected(**kw):
    try:
        run(**kw)
    except ValueError:
        return
    raise AssertionError(kw)
for days in [None,0,-1,True,1.5,'2']:
    rejected(**spec,days=days)
run(**spec,days=2)
task,=d['items']
run(False,op='check',id=task,kid='a')
now=datetime(2027,1,1)
rejected(op='check',kid='a',id=task)
run(False,op='check',id=task,kid='b')
now=datetime(2027,1,2)
assert set(status(d,now.date())['done'][task])=={'b'}
run(False,op='check',id=task,kid='a')
run(op='undo',id=d['log'][-1]['id'])
assert set(status(d,now.date())['done'][task])=={'b'}
run(**dict(spec,shared=True),days=2,id=task)
rejected(op='check',kid='a',id=task)
now=datetime(2027,1,3)
run(False,op='check',id=task,kid='a')
assert status(d,now.date())['balance']['a']==4
