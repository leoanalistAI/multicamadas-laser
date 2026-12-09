import { ChevronLeft, ChevronRight, TriangleAlert, X } from 'lucide-react'
import { useEffect, useMemo } from 'react'
import type { Camada } from '../api'
import { caminho, fmt } from '../geometria'
import { useApp } from '../store'

function Desenho(props: { camada: Camada; w: number; h: number; cor: string; grande?: boolean; rotulo: string }) {
  const { camada, w, h, cor, grande, rotulo } = props
  const corte = useMemo(() => caminho(camada.poligonos), [camada])
  const marcacao = useMemo(() => caminho(camada.marcacao), [camada])
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="h-full w-full" preserveAspectRatio="xMidYMid meet" role="img"
      aria-label={`${rotulo}: corte em vermelho${marcacao ? ', marcação em azul' : ''}`}>
      <rect width={w} height={h} fill="#17191d" />
      <path d={corte} fillRule="evenodd" fill={cor} fillOpacity={grande ? 0.22 : 0.9}
        stroke={grande ? '#ff0000' : 'none'} strokeWidth={1.4} vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
      {marcacao && (
        <path d={marcacao} fill="none" stroke={grande ? '#3b82ff' : '#6ea0ff'} strokeWidth={grande ? 1.4 : 1}
          vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
      )}
      {grande && <text x={3} y={h - 3} fontFamily="Arial" fontSize={3} fill="#e7e9ec">{rotulo}</text>}
    </svg>
  )
}

export function AbaCamadas(props: { camadas: Camada[]; cores: string[]; w: number; h: number }) {
  const { camadas, cores, w, h } = props
  const aberta = useApp((s) => s.camadaAberta)
  const definir = useApp((s) => s.definir)
  const n = camadas.length
  const rotulo = (i: number) => `C${String(i + 1).padStart(2, '0')}/${String(n).padStart(2, '0')}`
  const i = aberta !== null && aberta < n ? aberta : null

  useEffect(() => {
    if (i === null) return
    const tecla = (e: KeyboardEvent) => {
      if (e.key === 'Escape') definir({ camadaAberta: null })
      if (e.key === 'ArrowRight') definir({ camadaAberta: Math.min(n - 1, i + 1) })
      if (e.key === 'ArrowLeft') definir({ camadaAberta: Math.max(0, i - 1) })
    }
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [i, n, definir])

  if (i !== null) {
    const c = camadas[i]
    return (
      <div className="flex h-full flex-col">
        <div className="flex shrink-0 items-center gap-3 pb-3">
          <button type="button" onClick={() => definir({ camadaAberta: null })}
            className="flex items-center gap-1 rounded-md border border-linha px-2 py-1 text-suave hover:bg-elevado hover:text-texto">
            <X size={13} /> Todas
          </button>
          <span className="font-medium">Camada {i + 1} de {n}{i === 0 ? ' · fundo' : i === n - 1 ? ' · frente' : ''}</span>
          <span className="flex items-center gap-3 text-[12px] text-suave">
            <span className="flex items-center gap-1.5"><i className="h-0.5 w-4 bg-[#ff0000]" /> corte</span>
            {c.marcacao.length > 0 && <span className="flex items-center gap-1.5"><i className="h-0.5 w-4 bg-[#3b82ff]" /> marcação: onde colar as avulsas da camada {i + 2}</span>}
          </span>
          <span className="flex-1" />
          <span className="text-[12px] text-suave tabular-nums">{c.pecas} {c.pecas === 1 ? 'peça' : 'peças'} · {fmt(c.corte_mm / 1000, 2)} m de corte</span>
          <button type="button" disabled={i === 0} onClick={() => definir({ camadaAberta: i - 1 })} aria-label="Camada anterior"
            className="rounded-md border border-linha p-1 text-suave hover:bg-elevado disabled:opacity-30"><ChevronLeft size={15} /></button>
          <button type="button" disabled={i === n - 1} onClick={() => definir({ camadaAberta: i + 1 })} aria-label="Próxima camada"
            className="rounded-md border border-linha p-1 text-suave hover:bg-elevado disabled:opacity-30"><ChevronRight size={15} /></button>
        </div>
        <div className="min-h-0 flex-1 overflow-hidden rounded-md ring-1 ring-linha">
          <Desenho camada={c} w={w} h={h} cor={cores[i]} grande rotulo={rotulo(i)} />
        </div>
      </div>
    )
  }

  return (
    <div className="h-full overflow-y-auto">
      <div className="grid gap-4" style={{ gridTemplateColumns: `repeat(auto-fill, minmax(${w / h > 1 ? 260 : 190}px, 1fr))` }}>
        {camadas.map((c, k) => (
          <button key={k} type="button" onClick={() => definir({ camadaAberta: k })}
            className="group overflow-hidden rounded-lg border border-linha bg-painel text-left transition-colors hover:border-destaque">
            <div style={{ aspectRatio: `${w} / ${h}` }}><Desenho camada={c} w={w} h={h} cor={cores[k]} rotulo={rotulo(k)} /></div>
            <div className="flex items-center gap-2 border-t border-linha px-3 py-2">
              <span className="h-3 w-3 rounded-sm ring-1 ring-white/15" style={{ background: cores[k] }} />
              <span className="font-medium">Camada {k + 1}</span>
              <span className="flex-1" />
              {c.alerta && <TriangleAlert size={13} className="text-destaque" aria-label="Detalhe perdido" />}
              <span className="text-[12px] text-suave">{c.pecas} {c.pecas === 1 ? 'peça' : 'peças'}</span>
            </div>
          </button>
        ))}
      </div>
    </div>
  )
}
