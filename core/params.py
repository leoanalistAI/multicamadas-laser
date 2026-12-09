"""Parâmetros do quadro e presets. Ajuste os presets aqui."""
from dataclasses import dataclass, asdict, fields


@dataclass
class Parametros:
    camadas: int = 6
    largura: float = 200        # mm
    espessura: float = 3        # mm
    moldura: float = 10         # mm
    min_detalhe: float = 1.5    # mm
    ilha_min: float = 25        # mm²
    ponte: float = 2            # mm
    pontes: bool = False        # True = liga ilhas com ponte; False = peças avulsas
    inverter: bool = False      # claro = perto
    modo: str = "tom"           # "tom" ou "ia"
    mistura: float = 0.7        # no modo ia, quanto do tom entra
    detectar_fundo: bool = True

    @classmethod
    def de_dict(cls, d):
        nomes = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in nomes})

    def para_dict(self):
        return asdict(self)


PX_MM_PREVIEW = 3.0
PX_MM_EXPORTAR = 8.0

# Cada preset preenche só estes campos; o resto fica como o usuário deixou.
_BASE = {"ilha_min": 25, "pontes": False}
PRESETS = [
    {"id": "paisagem", "nome": "Paisagem", "descricao": "Cena cheia, silhuetas, pôr do sol",
     "valores": {**_BASE, "modo": "tom", "mistura": 0.7, "camadas": 6, "min_detalhe": 1.5, "detectar_fundo": False}},
    {"id": "retrato", "nome": "Retrato", "descricao": "Rosto de pessoa, foto de perto",
     "valores": {**_BASE, "modo": "ia", "mistura": 0.7, "camadas": 6, "min_detalhe": 1.5, "detectar_fundo": True}},
    {"id": "personagem", "nome": "Personagem", "descricao": "Figura com volume em fundo liso",
     "valores": {**_BASE, "modo": "ia", "mistura": 0.5, "camadas": 5, "min_detalhe": 2.0, "detectar_fundo": True}},
    {"id": "pet", "nome": "Pet", "descricao": "Bicho peludo: menos fiapo, mais volume",
     "valores": {**_BASE, "modo": "ia", "mistura": 0.6, "camadas": 6, "min_detalhe": 2.0, "detectar_fundo": True}},
    # Traço fino e respingos: tom puro (desenho chapado não tem relevo pra IA), poucas camadas,
    # detalhe fino pra não apagar o traço e ilha mínima alta pra engolir os respingos soltos.
    # Avulsas e não pontes: figura em fundo liso é ela mesma uma ilha, e as pontes atravessariam o quadro.
    {"id": "ilustracao", "nome": "Ilustração", "descricao": "Line art, mangá, tatuagem: traço fino e respingos",
     "valores": {**_BASE, "modo": "tom", "mistura": 0.7, "camadas": 4, "min_detalhe": 0.8, "ilha_min": 40,
                 "detectar_fundo": True}},
]
