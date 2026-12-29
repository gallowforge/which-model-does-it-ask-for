"""A planted library with a known answer: Client() asks for planted-default-1."""
__all__ = ['Client', 'Strict']
import json, os, urllib.request
def _send(model):
    r = urllib.request.Request(os.environ['OPENAI_BASE_URL'] + '/chat/completions', json.dumps({'model': model, 'messages': []}).encode(), {'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(r))['choices'][0]['message']['content']
class Client:
    """Talks.

    .. code-block:: python

        from plib import Client
        Client(model="planted-doc-3").ask("hi")
    """
    def __init__(self, model='planted-default-1'): self.model = model
    def ask(self, text): return _send(self.model)
class Strict:
    """Has no default."""
    def __init__(self, model): self.model = model
    def ask(self, text): return _send(self.model)
