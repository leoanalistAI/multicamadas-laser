"""Estado em memória do app: imagens, caches, modelo de IA e jobs de exportação."""
import threading
from collections import OrderedDict


class LRU:
    def __init__(self, maximo):
        self.maximo, self.d, self.trava = maximo, OrderedDict(), threading.Lock()

    def get(self, k):
        with self.trava:
            if k in self.d:
                self.d.move_to_end(k)
                return self.d[k]
        return None

    def put(self, k, v):
        with self.trava:
            self.d[k] = v
            self.d.move_to_end(k)
            while len(self.d) > self.maximo:
                self.d.popitem(last=False)


class ModeloIA:
    """Depth Anything carregado uma única vez, em segundo plano, na subida do servidor."""

    def __init__(self):
        self.estado, self.motivo, self.pipe = "carregando", "", None
        self.pronto = threading.Event()
        self.trava = threading.Lock()  # o modelo roda uma inferência por vez

    def carregar(self):
        try:
            from core.profundidade import carregar_modelo
            self.pipe = carregar_modelo()
            self.estado = "pronto"
        except ImportError:
            self.estado = "indisponivel"
            self.motivo = "torch/transformers não instalados (rode: pip install -r requirements-ia.txt)"
        except Exception as e:  # sem internet na 1ª vez, disco cheio etc.
            self.estado = "indisponivel"
            self.motivo = f"não foi possível carregar o modelo: {e}"
        finally:
            self.pronto.set()

    def iniciar(self):
        threading.Thread(target=self.carregar, daemon=True).start()


imagens = LRU(6)        # id -> {"rgb", "nome"}
preparados = LRU(8)     # (id, crop, detectar_fundo) -> (rgb preparado, recortou)
profundidades = LRU(8)  # mesma chave -> saída bruta do modelo
jobs = LRU(4)           # id -> dict do job de exportação
modelo = ModeloIA()
trava_calculo = threading.Lock()  # um fatiamento por vez: slider não empilha trabalho
