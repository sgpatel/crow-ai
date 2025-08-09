import os
from typing import Optional, Dict, Any
import httpx


class LLMClient:
    def __init__(self,
                 provider: Optional[str] = None,
                 base_url: Optional[str] = None,
                 api_key: Optional[str] = None,
                 timeout: float = 30.0):
        self.provider = (provider or os.environ.get('CROW_LLM_PROVIDER') or 'openai').lower()
        self.base_url = base_url or os.environ.get('CROW_LLM_BASE_URL')
        self.api_key = api_key or os.environ.get('CROW_LLM_API_KEY') or os.environ.get('OPENAI_API_KEY')
        self.timeout = timeout

    async def chat(self, model: str, system: str, user: str, temperature: float = 0.2) -> Dict[str, Any]:
        if self.provider in ('ollama',):
            return await self._chat_ollama(model, system, user, temperature)
        # default: OpenAI-compatible
        return await self._chat_openai(model, system, user, temperature)

    async def _chat_openai(self, model: str, system: str, user: str, temperature: float) -> Dict[str, Any]:
        base = self.base_url or 'https://api.openai.com'
        url = base.rstrip('/') + '/v1/chat/completions'
        headers = {'Content-Type': 'application/json'}
        if self.api_key:
            headers['Authorization'] = f'Bearer {self.api_key}'
        payload = {
            'model': model or 'gpt-4o-mini',
            'temperature': float(temperature),
            'messages': ([{'role':'system','content':system}] if system else []) + [{'role':'user','content': user}],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.post(url, headers=headers, json=payload)
            if r.status_code >= 400:
                return {'error': f'{r.status_code} {r.text[:200]}'}
            data = r.json()
            content = None
            try:
                content = data['choices'][0]['message']['content']
            except Exception:
                content = str(data)[:2000]
            return {'provider':'openai', 'model': payload['model'], 'content': content}

    async def _chat_ollama(self, model: str, system: str, user: str, temperature: float) -> Dict[str, Any]:
        base = self.base_url or 'http://localhost:11434'
        url = base.rstrip('/') + '/api/chat'
        payload = {
            'model': model or 'llama3.1',
            'stream': False,
            'messages': ([{'role':'system','content':system}] if system else []) + [{'role':'user','content': user}],
            'options': {'temperature': float(temperature)}
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.post(url, json=payload)
            if r.status_code >= 400:
                return {'error': f'{r.status_code} {r.text[:200]}'}
            data = r.json()
            content = None
            if isinstance(data, dict):
                # new schema: data['message']['content']
                content = (data.get('message') or {}).get('content') or data.get('response') or str(data)[:2000]
            else:
                content = str(data)[:2000]
            return {'provider':'ollama', 'model': payload['model'], 'content': content}
