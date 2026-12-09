import { ChevronDown } from 'lucide-react'
import { useEffect, useState, type CSSProperties, type ReactNode } from 'react'

const fmt = (v: number, casas: number) =>
  v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })

export function Deslizante(props: {
  rotulo: string
  valor: number
  min: number
  max: number
  passo: number
  unidade?: string
  dica?: string
  desativado?: boolean
  onChange: (v: number) => void
}) {
  const { rotulo, valor, min, max, passo, unidade, dica, desativado, onChange } = props
  const casas = passo >= 1 ? 0 : passo >= 0.1 ? 1 : 2
  const [texto, setTexto] = useState(fmt(valor, casas))
  useEffect(() => setTexto(fmt(valor, casas)), [valor, casas])
  const confirmar = () => {
    const n = parseFloat(texto.replace(',', '.'))
    if (Number.isFinite(n)) onChange(Math.min(max, Math.max(min, n)))
    else setTexto(fmt(valor, casas))
  }
  const pct = ((valor - min) / (max - min)) * 100
  return (
    <label className={`block ${desativado ? 'opacity-40 pointer-events-none' : ''}`} title={dica}>
      <div className="flex items-center justify-between mb-1">
        <span className="text-suave">{rotulo}</span>
        <span className="flex items-baseline gap-1">
          <input
            className="w-12 bg-transparent text-right text-texto tabular-nums rounded px-1 py-0.5 hover:bg-realce focus:bg-realce outline-none"
            value={texto}
            inputMode="decimal"
            aria-label={rotulo}
            onChange={(e) => setTexto(e.target.value)}
            onBlur={confirmar}
            onKeyDown={(e) => e.key === 'Enter' && (e.target as HTMLInputElement).blur()}
          />
          {unidade && <span className="text-apagado w-7 text-[11px]">{unidade}</span>}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={passo}
        value={valor}
        disabled={desativado}
        aria-label={rotulo}
        style={{ '--pct': `${pct}%` } as CSSProperties}
        onChange={(e) => onChange(parseFloat(e.target.value))}
      />
    </label>
  )
}

export function Chave(props: { rotulo: string; dica?: string; valor: boolean; onChange: (v: boolean) => void }) {
  const { rotulo, dica, valor, onChange } = props
  return (
    <button
      type="button"
      role="switch"
      aria-checked={valor}
      onClick={() => onChange(!valor)}
      className="flex w-full items-center justify-between gap-3 py-1 text-left group"
    >
      <span>
        <span className="text-suave group-hover:text-texto transition-colors">{rotulo}</span>
        {dica && <span className="block text-[11px] text-apagado leading-snug">{dica}</span>}
      </span>
      <span className={`relative h-[18px] w-8 shrink-0 rounded-full transition-colors ${valor ? 'bg-destaque' : 'bg-realce'}`}>
        <span className={`absolute top-[2px] h-[14px] w-[14px] rounded-full bg-white shadow transition-all ${valor ? 'left-[16px]' : 'left-[2px]'}`} />
      </span>
    </button>
  )
}

export function Segmentado<T extends string>(props: {
  rotulo?: string
  valor: T
  opcoes: { valor: T; rotulo: string; dica?: string; desativado?: boolean }[]
  onChange: (v: T) => void
}) {
  const { rotulo, valor, opcoes, onChange } = props
  return (
    <div>
      {rotulo && <div className="text-suave mb-1.5">{rotulo}</div>}
      <div className="grid auto-cols-fr grid-flow-col gap-0.5 rounded-md bg-base p-0.5 border border-linha" role="radiogroup" aria-label={rotulo}>
        {opcoes.map((o) => (
          <button
            key={o.valor}
            type="button"
            role="radio"
            aria-checked={valor === o.valor}
            disabled={o.desativado}
            title={o.dica}
            onClick={() => onChange(o.valor)}
            className={`rounded px-2 py-1 transition-colors disabled:opacity-40 ${
              valor === o.valor ? 'bg-realce text-texto shadow-sm' : 'text-suave hover:text-texto'
            }`}
          >
            {o.rotulo}
          </button>
        ))}
      </div>
    </div>
  )
}

export function Secao(props: { titulo: string; recolhivel?: boolean; abertaInicial?: boolean; children: ReactNode; extra?: ReactNode }) {
  const { titulo, recolhivel, abertaInicial = true, children, extra } = props
  const [aberta, setAberta] = useState(abertaInicial)
  const cab = (
    <span className="text-[11px] font-semibold uppercase tracking-wider text-apagado">{titulo}</span>
  )
  return (
    <section className="border-b border-linha">
      {recolhivel ? (
        <button
          type="button"
          aria-expanded={aberta}
          onClick={() => setAberta(!aberta)}
          className="flex w-full items-center justify-between px-4 py-3 hover:bg-elevado/60"
        >
          {cab}
          <ChevronDown size={14} className={`text-apagado transition-transform ${aberta ? '' : '-rotate-90'}`} />
        </button>
      ) : (
        <div className="flex items-center justify-between px-4 pt-3.5 pb-2">{cab}{extra}</div>
      )}
      {(!recolhivel || aberta) && <div className="px-4 pb-4">{children}</div>}
    </section>
  )
}

export function Grupo(props: { titulo: string; children: ReactNode }) {
  return (
    <div className="space-y-3">
      <div className="text-[11px] text-apagado pt-1">{props.titulo}</div>
      {props.children}
    </div>
  )
}
