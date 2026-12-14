"""Side-effect-free outreach policy. Persist reservations before any transport."""
import hashlib
import re


def budget(policy, now):
    hard = min(6, int(policy['limit_per_day']))
    if policy.get('outreach') is not True:
        return hard
    return min(hard, 2 if now.hour < 8 else 4 if now.hour < 14 else 5 if now.hour < 17 else 6)


def fingerprint(card):
    words = sorted(set(re.findall(r'\w{4,}', card['proposta'].casefold())))
    return hashlib.sha256(' '.join(words).encode()).hexdigest()


def choose(policy, state, now, revision, last):
    if policy.get('enabled') is not True or policy.get('outreach') is not True or state.get('muted'):
        return None
    ts = now.timestamp()
    if not 9 <= now.hour < 21 or ts-last < max(30, policy.get('idle_minutes',30))*60:
        return None
    history = state.get('outbox', [])
    if sum(r['day']==str(now.date()) for r in history)>=2 or any(ts-r['at']<14400 for r in history):
        return None
    for card in sorted(state['cards'],key=lambda x:x['destino']!='decisão'):
        if card['destino'] not in ('decisão','conversa') or card['rev']!=revision or not 0<=ts-card['at']<43200:
            continue
        if any((r['hash']==fingerprint(card) and ts-r['at']<604800) or
               (r['topic']==card['id'] and ts-r['at']<86400) for r in history):
            continue
        return card
    return None


def reserve(state, card, now):
    row = dict(at=now.timestamp(), day=str(now.date()), topic=card['id'], tipo=card['tipo'],
               hash=fingerprint(card), status='reserved')
    state['outbox'] = [r for r in state.get('outbox',[]) if now.timestamp()-r['at']<2592000]+[row]
    return row


def feedback(state, text, now):
    reply = text.strip().casefold().rstrip('!. ')
    if reply in ('pause as iniciativas','pare as iniciativas','não me envie mais iniciativas','pausar iniciativas','pare de puxar assunto'):
        state['muted'] = True
        return
    votes = {'isso foi útil':'útil','foi útil':'útil','isso não ajudou':'dispensável',
             'isso já foi resolvido':'repetido','isso está errado':'incorreto'}
    if reply not in votes or not state.get('outbox'):
        return
    row = state['outbox'][-1]
    if 'vote' not in row and 0<=now.timestamp()-row['at']<43200:
        row['vote'] = votes[reply]
        state.setdefault('feedback',[]).append(dict(at=now.timestamp(),tipo=row['tipo'],voto=row['vote']))
