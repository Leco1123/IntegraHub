# **IntegraHub**

**Plataforma Corporativa de Automação e Integração Contábil**

Desenvolvida para a Franco Contabilidade

---

##  **Visão Geral**

O **IntegraHub** é uma plataforma corporativa integrada, desenvolvida para otimizar, padronizar e automatizar os fluxos operacionais da equipe de Integração da **Franco Contabilidade**.

Ele unifica em um único ambiente funcionalidades que antes eram distribuídas entre sistemas, planilhas e exportações manuais, oferecendo:

- Controle operacional centralizado
- Processos inteligentes e automatizados
- BI dinâmico com análise instantânea
- Gestão administrativa completa da equipe
- Repositório estruturado de documentos internos
- Ferramentas auxiliares de alto impacto (macros, formatadores, consultas, POPs, CFOP etc.)

O projeto substitui operações manuais e fragmentadas por um ecossistema **rápido, seguro, moderno e escalável**.

---

##  **Propósito do Sistema**

Antes do IntegraHub, o fluxo dependia:

- Do sistema WorkFlow
- Exportações manuais de arquivos `.csv`, `.xls` ou `.xlsx`
- Construção manual de análises no Power BI
- Organização descentralizada de POPs e documentos internos

Com o IntegraHub, todo o ciclo se tornou automatizado e integrado.

---

#  **Módulos Principais**

A plataforma é composta por módulos independentes, cada um especializado em uma etapa do processo:

| Módulo | Propósito |
| --- | --- |
| **IntegraFlow** | Controle completo das atividades da equipe |
| **IntegraAnalytics** | BI dinâmico com filtros corporativos |
| **IntegraDocs** | Documentos POP, CFOP, Folha e Fiscal |
| **IntegraBalanceX** | Formatador padronizado de balancetes |
| **IntegraAdmin Hub** | Administração de usuários, permissões e status |
| **Macros Operacionais (Maritaca, Bob Lee etc.)** | Ferramentas auxiliares internas |

---

#  **Arquitetura do Sistema**

O IntegraHub segue um modelo modular corporativo:

```
┌──────────────────────────────────────────────┐
│                  IntegraHub                  │
├──────────────────────────────────────────────┤
│                  Aplicação UI (PySide6)      │
│  Dashboard central, módulos, painéis e fluxos│
├──────────────────────────────────────────────┤
│       Camada de Serviços e Lógica Interna    │
│  Regras de negócio, validações e controles   │
├──────────────────────────────────────────────┤
│          Camada de Dados (MySQL/MariaDB)     │
│ Pool de conexões · Tabelas normalizadas      │
├──────────────────────────────────────────────┤
│    Processos Auxiliares (Pandas, xlwings)    │
│ Tratamento de dados, planilhas e POPs        │
└──────────────────────────────────────────────┘

```

---

#  **Segurança**

- Gerenciamento de acesso por **função** (admin/user)
- Controle de abertura de módulos
- Hash seguro de senhas
- Logs de acesso, permissões e atividades
- Pool de conexões para estabilidade e performance

---

#  **Painel Geral — Dashboard Inicial**

![image.png](attachment:44cae5f2-6bcb-4b6d-b529-86ab06226923:image.png)

---

#  **IntegraAdmin Hub**

### ✓ Gestão de usuários

### ✓ Gestão de funções

### ✓ Controle de acesso a módulos

### ✓ Status operacionais

### ✓ Histórico de login

**Tela de Usuários:**

![image.png](attachment:1913655b-d585-41c8-8478-4ad65a885dbb:image.png)

**Controle de Status e Permissões:**

![image.png](attachment:24c132ad-c9d4-4211-8932-484da39abb72:image.png)

---

#  **IntegraAnalytics — BI Dinâmico**

Análises corporativas integradas diretamente ao banco do IntegraFlow.

- Filtros por módulo, período, status
- Indicadores de integradas x pendentes
- Gráficos de barras e pizza
- Exportação CSV
- Tabelas dinâmicas filtradas
- 

![image.png](attachment:5c2db8bc-a102-4cc4-ab6e-6927da0f49c6:image.png)

---

#  **IntegraFlow — Controle Operacional**

Fluxo completo de:

- Empresas
- Prioridades
- Responsáveis (P1 e P2)
- Status operacionais
- Snapshots
- Conclusão e reversão de atividades

![image.png](attachment:230f2f5d-d1ed-49fb-b17b-650718e774a3:image.png)

---

#  **IntegraDocs — Documentos Corporativos**

### Módulo de POPs

- Importação e edição
- Exclusão e versionamento interno

![image.png](attachment:b5a22cc1-4ed0-4f73-bbee-d07cafc2bb60:image.png)

### Módulo de Suporte

- Abertura de chamados
- Sugestões de melhoria
- Controle de resolução

![image.png](attachment:b0fe730e-7e43-4061-a136-581c53e4c17b:image.png)

### Módulo CFOP

- Busca instantânea
- Filtros
- Favoritos
- Importação de CSV

![image.png](attachment:bc1d2443-748a-4aff-ba8d-6fc73fbe49ea:image.png)

### Módulo Folha

- Tabelas 1 e 2
- Consultas independentes

![image.png](attachment:2246fd4b-07d3-4b14-bad3-dc6235a5ead9:image.png)

---

#  **IntegraBalanceX — Formatador de Balancetes**

- Padronização automática
- Remoção opcional de cabeçalho
- Tratamento rápido em Excel

![image.png](attachment:9e8f5ac2-c9e3-426c-83ee-fb46445f4615:image.png)

---

#  **Ferramentas Auxiliares (Macros)**

### Macro Maritaca

Macro desenvolvida para classificação de contas contábeis, automatizando esse serviço manual

### Macro Bob Lee

### Macro Fiscal

### BalanceFx

*(com estados visuais de pronto, desenvolvimento ou bloqueado)*

Incluídos no painel principal.

---

#  **Benefícios Corporativos**

- Redução drástica de tempo operacional
- Padronização dos procedimentos internos
- Maior confiabilidade e rastreabilidade
- Centralização de documentos críticos
- Gestão administrativa simplificada
- Análises em tempo real sem Power BI externo
- Base sólida para auditorias internas

---

#  **Impacto Mensurável**

- Processos antes manuais → totalmente automatizados
- Eliminação de exportações manuais
- Consultas rápidas de CFOP, Folha e Fiscal
- BI instantâneo sem ferramentas externas
- Equipe mais rápida, com menos retrabalho

---

#  **Roadmap Corporativo**

- [ok]  Integração API externa
- [ok]  Logs avançados de auditoria
- [ok]  Dashboard interativo em tempo real
- [ok]  Versão web (futuro)
- [ok]  Notificações push internas
- [ok]  Versionamento de POPs

---

#  **Tecnologias Utilizadas**

- Python 3.11
- PySide6
- MySQL / MariaDB
- Pandas
- xlwings / openpyxl
- PyInstaller
- Estrutura modular e escalável

---

#  **Considerações Finais**

O IntegraHub consolida em um único ecossistema todas as operações críticas da equipe de Integração da Franco Contabilidade, elevando a eficiência, a padronização e a governança dos processos internos.

Ele foi projetado para crescer, receber novos módulos e sustentar o aumento de demandas operacionais da empresa.
