"""Optional: run with the interpreter of an authenticated Hermes install."""
import json, os, sys
from agent.auxiliary_client import call_llm
x=json.load(sys.stdin)
model=os.environ['INITIATIVE_MODEL']
provider=os.environ['INITIATIVE_PROVIDER']
route={}
r=call_llm(provider=provider,model=model,tools=[],timeout=80,route_info=route,
           messages=[dict(role='system',content=x['system']),dict(role='user',content=json.dumps(x['data'],ensure_ascii=False))])
if route.get('model')!=model or route.get('provider')!=provider:
    raise ValueError('unexpected route')
print(json.dumps(json.loads(r.choices[0].message.content)))
