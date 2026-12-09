import type { Poligono, Ponto } from './api'

const anel = (pts: Ponto[]) => 'M' + pts.map(([x, y]) => `${x},${y}`).join('L') + 'Z'

/** Path SVG (em mm) de uma lista de polígonos com furos. Use fill-rule evenodd. */
export function caminho(pols: Poligono[]): string {
  return pols.map((p) => anel(p.e) + p.f.map(anel).join('')).join('')
}

export const fmt = (v: number, casas = 0) =>
  v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })
