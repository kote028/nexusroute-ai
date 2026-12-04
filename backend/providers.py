import asyncio
import re
from dataclasses import dataclass,asdict

@dataclass(frozen=True)
class Model:
    id: str
    price_per_token: int
    context_window: int=8192
    provider: str='deterministic-mock'
    simulation: bool=True

MODELS={m.id:m for m in [Model('mock-small',1),Model('mock-strong',5)]}

def route(prompt,model,mode):
    complex_query=any(w in prompt.lower() for w in ('prove','algorithm','reason','code')) or len(prompt)>800
    selected=model if model!='auto' else ('mock-strong' if mode=='maximum_quality' or (mode=='balanced' and complex_query) else 'mock-small')
    return MODELS[selected],dict(selected_model=selected,predicted_difficulty='complex' if complex_query else 'simple',confidence_score=None,reasons=['Explicit model' if model!='auto' else 'Keyword/length rule; not a calibrated classifier'],simulation=True)

class MockProvider:
    async def complete(self,prompt,max_tokens):
        await asyncio.sleep(0)
        match=re.fullmatch(r'\s*(?:Calculate )?(\d{1,8})\s*([+*-])\s*(\d{1,8})\s*\??\s*',prompt)
        if match:
            a,op,b=match.groups();a,b=int(a),int(b)
            answer=str({'+':lambda:a+b,'-':lambda:a-b,'*':lambda:a*b}[op]())
        else: answer='Offline deterministic demonstration. No language model was called. Input received: '+prompt
        return ' '.join(answer.split()[:max_tokens])
