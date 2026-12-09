import { useEffect } from 'react'
import { api } from './api'
import { useApp } from './store'

/** Refaz o preview 300 ms depois da última mudança; cancela o pedido anterior. */
export function usePreview() {
  const imagemId = useApp((s) => s.imagem?.id)
  const params = useApp((s) => s.params)
  const crop = useApp((s) => s.crop)
  const recortando = useApp((s) => s.recortando)

  useEffect(() => {
    if (!imagemId || recortando) return
    const ctrl = new AbortController()
    const t = setTimeout(async () => {
      useApp.setState({ calculando: true })
      try {
        const preview = await api.preview({ imagem_id: imagemId, crop, params }, ctrl.signal)
        useApp.setState({ preview, erro: null, calculando: false })
      } catch (e) {
        if ((e as Error).name === 'AbortError') return
        useApp.setState({ erro: (e as Error).message, calculando: false })
      }
    }, 300)
    return () => {
      clearTimeout(t)
      ctrl.abort()
    }
  }, [imagemId, params, crop, recortando])
}
