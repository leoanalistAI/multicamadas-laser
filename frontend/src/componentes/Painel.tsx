import { Brush, Dog, Mountain, PersonStanding, Sparkles, User, type LucideIcon } from 'lucide-react'
import type { Params } from '../api'
import { presetAtivo, useApp } from '../store'
import { Chave, Deslizante, Grupo, Secao, Segmentado } from './controles'

const ICONES: Record<string, LucideIcon> = { paisagem: Mountain, retrato: User, personagem: PersonStanding, pet: Dog, ilustracao: Brush }

export function Painel() {
  const config = useApp((s) => s.config)
  const params = useApp((s) => s.params)
  const saude = useApp((s) => s.saude)
  const ajustar = useApp((s) => s.ajustar)
  const aplicarPreset = useApp((s) => s.aplicarPreset)
  const ativo = presetAtivo(config, params)
  const semIA = saude?.ia === 'indisponivel'
  const lim = (k: keyof Params, padrao: [number, number]) => (config?.limites[k] as [number, number] | undefined) ?? padrao

  return (
    <aside className="flex w-[300px] shrink-0 flex-col overflow-y-auto border-r border-linha bg-painel">
      <Secao titulo="Tipo de imagem">
        <div className="grid grid-cols-2 gap-2">
          {config?.presets.map((p, i) => {
            const sozinho = i === config.presets.length - 1 && config.presets.length % 2 === 1
            const Icone = ICONES[p.id] ?? Sparkles
            const bloqueado = semIA && p.valores.modo === 'ia'
            const sel = ativo === p.id
            return (
              <button
                key={p.id}
                type="button"
                disabled={bloqueado}
                aria-pressed={sel}
                title={bloqueado ? `Precisa do modo IA. ${saude?.motivo ?? ''}` : p.descricao}
                onClick={() => aplicarPreset(p.id)}
                className={`flex ${sozinho ? 'col-span-2 flex-row items-center gap-3' : 'flex-col items-start gap-2'} rounded-lg border p-3 text-left transition-colors disabled:opacity-40 ${
                  sel ? 'border-destaque bg-destaque/10' : 'border-linha bg-elevado hover:border-apagado'
                }`}
              >
                <Icone size={18} className={sel ? 'text-destaque' : 'text-suave'} />
                <span>
                  <span className="block font-medium text-texto">{p.nome}</span>
                  <span className="block text-[11px] leading-snug text-apagado">{p.descricao}</span>
                </span>
              </button>
            )
          })}
        </div>
        {saude?.ia === 'carregando' && (
          <p className="mt-3 text-[11px] text-apagado">Carregando o modelo de IA… os presets com IA esperam ele ficar pronto.</p>
        )}
        {semIA && <p className="mt-3 text-[11px] text-perigo/90">Modo IA indisponível: {saude?.motivo}</p>}
      </Secao>

      <Secao titulo="Quadro">
        <div className="space-y-3">
          <Deslizante rotulo="Camadas" valor={params.camadas} min={lim('camadas', [2, 12])[0]} max={lim('camadas', [2, 12])[1]} passo={1}
            onChange={(v) => ajustar({ camadas: Math.round(v) })} />
          <Deslizante rotulo="Largura" unidade="mm" valor={params.largura} min={50} max={600} passo={5}
            dica="Largura final do quadro. A altura acompanha a proporção da imagem."
            onChange={(v) => ajustar({ largura: v })} />
        </div>
      </Secao>

      <Secao titulo="Avançado" recolhivel abertaInicial={false}>
        <div className="space-y-5">
          <Grupo titulo="Profundidade">
            <Segmentado
              valor={params.modo}
              onChange={(v) => ajustar({ modo: v })}
              opcoes={[
                { valor: 'tom', rotulo: 'Tom', dica: 'Claro = longe, escuro = perto. Paisagem e silhueta.' },
                { valor: 'ia', rotulo: 'IA + tom', dica: semIA ? saude?.motivo : 'Relevo estimado por IA misturado com o tom. Retrato, pet, objeto.', desativado: semIA },
              ]}
            />
            <Deslizante rotulo="Mistura do tom" valor={params.mistura} min={0} max={1} passo={0.05}
              desativado={params.modo !== 'ia'}
              dica="0 = só o relevo da IA. 1 = só o tom. O tom segura olho, cabelo e sombra."
              onChange={(v) => ajustar({ mistura: v })} />
            <Chave rotulo="Inverter" dica="Claro passa a ser perto" valor={params.inverter} onChange={(v) => ajustar({ inverter: v })} />
            <Chave rotulo="Detectar fundo liso" dica="Fundo chapado vai inteiro pra camada 1" valor={params.detectar_fundo} onChange={(v) => ajustar({ detectar_fundo: v })} />
          </Grupo>

          <Grupo titulo="Material">
            <Deslizante rotulo="Espessura" unidade="mm" valor={params.espessura} min={1} max={10} passo={0.5} onChange={(v) => ajustar({ espessura: v })} />
            <Deslizante rotulo="Moldura" unidade="mm" valor={params.moldura} min={lim('moldura', [2, 60])[0]} max={40} passo={1} onChange={(v) => ajustar({ moldura: v })} />
          </Grupo>

          <Grupo titulo="Limpeza pro laser">
            <Deslizante rotulo="Detalhe mínimo" unidade="mm" valor={params.min_detalhe} min={0.5} max={5} passo={0.1}
              dica="Fiapos e buracos menores que isso são removidos."
              onChange={(v) => ajustar({ min_detalhe: v })} />
            <Deslizante rotulo="Ilha mínima" unidade="mm²" valor={params.ilha_min} min={0} max={200} passo={5}
              dica="Peça solta menor que isso some. Maior vira avulsa (ou ganha ponte)."
              onChange={(v) => ajustar({ ilha_min: v })} />
            <Segmentado
              rotulo="Peças soltas"
              valor={params.pontes ? 'pontes' : 'avulsas'}
              onChange={(v) => ajustar({ pontes: v === 'pontes' })}
              opcoes={[
                { valor: 'avulsas', rotulo: 'Avulsas', dica: 'Viram peças separadas, coladas sobre a marcação azul da camada de trás.' },
                { valor: 'pontes', rotulo: 'Pontes', dica: 'Ficam presas à moldura por uma ponte de material.' },
              ]}
            />
            {params.pontes && (
              <Deslizante rotulo="Largura da ponte" unidade="mm" valor={params.ponte} min={0.5} max={6} passo={0.5} onChange={(v) => ajustar({ ponte: v })} />
            )}
          </Grupo>
        </div>
      </Secao>
    </aside>
  )
}
