"""Demonstração determinística. Não usa um modelo."""
import json,sys
x=json.load(sys.stdin)
i=x['data']['ativos'][0]
action='Preparar rascunho com as confirmações que faltam.' if x['mode']=='review' else 'Comparar a lista atual com as decisões anteriores antes de sugerir a próxima etapa.'
print(json.dumps({'itens':[dict(id=i[0],ref=0,tipo='pendência',fato=i[4],proposta=action,descartar='Se já foi resolvido',destino='manhã')]}))
