# utils_vigencia.py
# -----------------------------------------------------------
# Sistema de "Mês de Vigência" para usar no IntegraFlow,
# IntegraAnalytics ou qualquer outro módulo.
# -----------------------------------------------------------

from __future__ import annotations
from dataclasses import dataclass
from datetime import date, datetime


@dataclass
class Vigencia:
    ano: int
    mes: int

    # ================================
    # FORMATOS
    # ================================
    @property
    def mm_yyyy(self) -> str:
        """Retorna ex: '12/2025'"""
        return f"{self.mes:02d}/{self.ano}"

    @property
    def yyyymm(self) -> str:
        """Retorna ex: '202512'"""
        return f"{self.ano}{self.mes:02d}"

    # ================================
    # AJUSTES
    # ================================
    def anterior(self) -> "Vigencia":
        """Retorna mês anterior"""
        mes = self.mes - 1
        ano = self.ano
        if mes == 0:
            mes = 12
            ano -= 1
        return Vigencia(ano, mes)

    def proximo(self) -> "Vigencia":
        """Retorna próximo mês"""
        mes = self.mes + 1
        ano = self.ano
        if mes == 13:
            mes = 1
            ano += 1
        return Vigencia(ano, mes)

    # ================================
    # Criação estática
    # ================================
    @staticmethod
    def atual() -> "Vigencia":
        """Vigência = mês atual"""
        hoje = date.today()
        return Vigencia(hoje.year, hoje.month)

    @staticmethod
    def com_regra_limite(dia_limite: int = 5) -> "Vigencia":
        """
        Regra opcional:
        - Até o dia `dia_limite`, considerar o mês ANTERIOR.
        - Após isso, vigência = mês atual.
        """
        hoje = date.today()

        if hoje.day <= dia_limite:
            ano = hoje.year
            mes = hoje.month - 1
            if mes == 0:
                mes = 12
                ano -= 1
            return Vigencia(ano, mes)

        return Vigencia(hoje.year, hoje.month)
