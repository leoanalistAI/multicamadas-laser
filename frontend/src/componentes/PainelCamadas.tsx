import { Eye, EyeOff, RotateCcw, TriangleAlert } from 'lucide-react'
import type { Camada } from '../api'
import { fmt } from '../geometria'
import { useApp, useCores, useVisiveis } from '../store'
import { Secao, Segmentado } from './controles'

function Indicador(props: { rotulo: string; valor: string; unidade?: string; dica?: string; alerta?: boolean }) {
  return (
    <div className="rounded-md border border-linha bg-elevado px-2.5 py-2" title={props.dica}>
      <div className="text-[11px] text-apagado">{props.rotulo}</div>
      <div className={`mt-0.5 text-[15px] font-medium tabular-nums ${props.alerta ? 'text-destaque-forte' : 'text-texto'}`}>
        {props.valor}{props.unidade && <span className="ml-1 text-[11px] font-normal text-suave">{props.unidade}</span>}
      </div>
    </div>
  )
}

function motivo(c: Camada) {
  const partes: string[] = []
  if (c.removidas) partes.push(`${c.removidas} ${c.removidas === 1 ? 'ilha pequena removida' : 'ilhas pequenas removidas'}`)
  if (c.perdido > 0.08) partes.push(`${fmt(c.perdido * 100)}% do desenho apagado na limpeza`)
  return partes.join(' · ')
}

export function PainelCamadas() {
  const preview = useApp((s) => s.preview)
  const paleta = useApp((s) => s.paleta)
  const manuais = useApp((s) => s.coresManuais)
  const alternar = useApp((s) => s.alternarVisivel)
  const mostrarTodas = useApp((s) => s.mostrarTodas)
  const pintar = useApp((s) => s.pintar)
  const limparCores = useApp((s) => s.limparCores)
  const definir = useApp((s) => s.definir)
  const cores = useCores()
  const visiveis = useVisiveis()
  if (!preview) return <aside className="w-[280px] shrink-0 border-l border-linha bg-painel" />
  const ind = preview.indicadores
  const n = preview.camadas.length
  const temOculta = visiveis.some((v) => !v)
  const temManual = Object.keys(manuais).length > 0

  return (
    <aside className="flex w-[280px] shrink-0 flex-col overflow-y-auto border-l border-linha bg-painel">
      <Secao titulo="Indicadores">
        <div className="grid grid-cols-2 gap-2">
          <div className="col-span-2">
            <Indicador rotulo="Tamanho final" valor={`${fmt(ind.largura_mm)} × ${fmt(ind.altura_mm)}`} unidade="mm" />
          </div>
          <Indicador rotulo="Profundidade" valor={fmt(ind.profundidade_mm, ind.profundidade_mm % 1 ? 1 : 0)} unidade="mm" dica={`${n} camadas empilhadas`} />
          <Indicador rotulo="Corte" valor={fmt(ind.corte_m, 1)} unidade="m" dica="Comprimento total de corte, somando todas as camadas" />
          <Indicador rotulo="Peças" valor={String(ind.pecas)} dica={`${n} placas + ${ind.avulsas} avulsas para colar`} />
          <Indicador rotulo="Detalhes removidos" valor={String(ind.removidas)} alerta={ind.removidas > 0}
            dica="Ilhas menores que a ilha mínima, descartadas" />
        </div>
        <p className="mt-2 text-[11px] leading-snug text-apagado">
          Peças, removidos e corte são estimativas do preview; os valores finais saem na exportação.
        </p>
      </Secao>

      <Secao titulo="Camadas" extra={
        <span className="flex items-center gap-1">
          {temOculta && <button type="button" onClick={mostrarTodas} className="text-[11px] text-suave hover:text-texto">Mostrar todas</button>}
        </span>}>
        <div className="mb-3 flex items-center gap-2">
          <div className="flex-1">
            <Segmentado valor={paleta} onChange={(v) => definir({ paleta: v })}
              opcoes={[
                { valor: 'imagem', rotulo: 'Da imagem', dica: 'Cor mediana da imagem em cada camada' },
                { valor: 'madeira', rotulo: 'Madeira', dica: 'Degradê de madeira clara a escura' },
              ]} />
          </div>
          <button type="button" onClick={limparCores} disabled={!temManual} title="Descartar as cores escolhidas à mão" aria-label="Descartar as cores escolhidas à mão"
            className="rounded-md border border-linha p-1.5 text-suave hover:bg-elevado hover:text-texto disabled:opacity-30">
            <RotateCcw size={13} />
          </button>
        </div>
        <ul className="-mx-2">
          {preview.camadas.map((_, k) => n - 1 - k).map((i) => {
            const c = preview.camadas[i]
            const visivel = visiveis[i]
            return (
              <li key={i} className={`group flex items-center gap-2 rounded-md px-2 py-1.5 hover:bg-elevado ${visivel ? '' : 'opacity-45'}`}>
                <button type="button" onClick={() => alternar(i)} aria-pressed={visivel}
                  aria-label={`${visivel ? 'Ocultar' : 'Mostrar'} camada ${i + 1}`} className="text-suave hover:text-texto">
                  {visivel ? <Eye size={14} /> : <EyeOff size={14} />}
                </button>
                <label className="relative h-5 w-5 shrink-0 cursor-pointer overflow-hidden rounded ring-1 ring-white/15" style={{ background: cores[i] }}
                  title={`Cor da camada ${i + 1}: ${cores[i]}`}>
                  <input type="color" value={cores[i]} onChange={(e) => pintar(i, e.target.value)}
                    aria-label={`Cor da camada ${i + 1}`} className="absolute inset-0 h-full w-full cursor-pointer opacity-0" />
                </label>
                <button type="button" className="min-w-0 flex-1 text-left" onClick={() => definir({ aba: 'camadas', camadaAberta: i })}
                  title="Abrir esta camada">
                  <span className="text-texto">Camada {i + 1}</span>
                  <span className="ml-1.5 text-[11px] text-apagado">{i === 0 ? 'fundo' : i === n - 1 ? 'frente' : ''}</span>
                </button>
                {c.alerta && <span title={`Detalhe perdido: ${motivo(c)}`}><TriangleAlert size={13} className="text-destaque" aria-label={`Detalhe perdido: ${motivo(c)}`} /></span>}
                {c.avulsas > 0 && (
                  <span className="rounded bg-realce px-1.5 py-0.5 text-[11px] tabular-nums text-suave" title={`${c.avulsas} ${c.avulsas === 1 ? 'peça avulsa' : 'peças avulsas'} para colar na camada ${i}`}>
                    {c.avulsas} {c.avulsas === 1 ? 'avulsa' : 'avulsas'}
                  </span>
                )}
                {c.pontes > 0 && (
                  <span className="rounded bg-realce px-1.5 py-0.5 text-[11px] tabular-nums text-suave" title="Pontes ligando ilhas à moldura">
                    {c.pontes} {c.pontes === 1 ? 'ponte' : 'pontes'}
                  </span>
                )}
              </li>
            )
          })}
        </ul>
      </Secao>
    </aside>
  )
}
