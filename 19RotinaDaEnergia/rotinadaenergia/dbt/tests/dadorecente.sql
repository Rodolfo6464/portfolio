-- O ONS publica com cerca de dois dias de atraso. Além do limite, a rotina para em vez de repetir um boletim velho.
select max(dia) as ultimo from {{ ref('qualidade') }}
having max(dia) < date '{{ var("hoje") }}' - {{ var('atraso') }}
