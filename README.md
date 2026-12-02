# NIR Calibration Assistant — Auditoria de Qualidade & Diagnóstico

Aplicação desktop profissional para **Auditoria de Qualidade Espectral, Detecção de Outliers e Diagnóstico de Calibração** para o sensor industrial **NIROne (Cefem / EDIT)**.

O sistema substitui rotinas manuais frágeis e scripts rígidos por uma arquitetura quimiométrica auditável com interface gráfica moderna em **CustomTkinter** e gráficos interativos **Matplotlib**, assegurando rastreabilidade completa e conformidade metodológica em calibrações NIR industriais.

---

## 🚀 Principais Funcionalidades

### 1. Parsing Fiel do Formato Híbrido NIRControl
- Suporte a encoding `cp1252` (padrão francês/europeu do NIRControl) com fallback transparente para `latin1` e `utf-8`.
- Tratamento do padrão misto: cabeçalho com ponto e vírgula (`;`), linhas de dados com vírgula (`,`) e vírgula extra no final da linha.
- Agrupamento dinâmico por `sample_id` via parsing da coluna `nom` (`SX_1` -> `SX`), **eliminando o erro de fatiamento fixo de 10 em 10 linhas** e suportando amostras reais com qualquer quantidade de leituras (8, 9, 10 ou mais).
- **Validação de Integridade Analítica:** Alerta automático caso leituras de uma mesma amostra apresentem valores de referência laboratorial ($P_1$) divergentes (como duplicidade de nomes em datas distintas).

### 2. Detecção de Outliers em Dois Níveis
- **Nível 1 — Estabilidade Intra-Amostra (Oscilações na mesma amostra):**
  - Identifica leituras individuais anômalas (ex.: operador mexeu o suporte, poeira ou bolhas de ar na areia) através de **Z-score robusto baseado em Mediana e MAD (*Median Absolute Deviation*)** restrito aos filtros ópticos $F_1, F_2, F_3, F_4$.
  - Gráfico dinâmico de perfil dos filtros destacando em vermelho os pontos discrepantes.
- **Nível 2 — Outliers de Calibração Global (Entre Amostras):**
  - Regressão Linear Múltipla ($F_1..F_4 \to P_1$) com **Validação Cruzada Leave-One-Out (LOOCV)** analítica.
  - Diagnóstico completo por amostra: **Resíduos Padronizados/Studentizados**, **Alavancagem Óptica (*Leverage* $h_{ii}$)** e **Distância de Cook ($D_i$)**, identificando erros de referência química ou desvios de calibração.

### 3. Curadoria Manual Auditável (Regra de Ouro)
- **O software NUNCA exclui amostras ou leituras automaticamente sem autorização humana.**
- Painel interativo com checkboxes individuais por leitura e botões de exclusão/restauração por amostra.
- **Justificativa Obrigatória:** Ao desmarcar qualquer ponto ou amostra, um diálogo modal exige a observação técnica do operador (com sugestões pré-configuradas para agilidade).
- **Recálculo Reativo em Tempo Real:** As métricas de calibração ($R^2$, $R^2_{cv}$, RMSE e RMSECV) e a equação matemática são recalculadas instantaneamente a cada clique!

### 4. Gráficos Diagnósticos & Exportação
- **Gráfico 1: Umidade Real ($P_1$) vs. Estimada ($\hat{P}_1$):** Linha de identidade $y = x$, linha de regressão, rótulos de cada amostra (`S2`, `S4`, etc.) e destaque visual em vermelho para outliers sinalizados.
- **Gráfico 2: Distribuição de Resíduos por Amostra:** Barras de resíduo em % de umidade com faixas de tolerância analítica ($\pm 1\%$ e $\pm 2\%$).
- **Exportação Flexível para o NIRControl:**
  - *Todas as leituras válidas* (ativas).
  - *Média consolidada por amostra* (uma linha sintética por amostra ativa).
  - *Leitura mais próxima do centroide* (a medição mais estável e representativa da amostra).
- **Exportação de Relatório de Auditoria:** Arquivos `.xlsx` (com abas de KPIs, log detalhado e diagnósticos) e `.csv` (UTF-8 com BOM).

---

## 🛠️ Arquitetura do Software

O projeto segue rigorosamente os princípios de separação de responsabilidades (SoC):

```
NIR_Analysis/
├── data/
│   └── calibration.csv             # Arquivo bruto exportado pelo NIRControl
├── src/
│   ├── loader.py                   # Parser fiel e validação de consistência do CSV
│   ├── outlier_detector.py         # Algoritmos MAD (Nível 1) e Leverage/Cook (Nível 2)
│   ├── regression.py               # Regressão MLR, LOOCV e métricas quimiométricas
│   ├── exporter.py                 # Exportador nativo NIRControl e relatórios XLSX/CSV
│   └── gui/                        # Camada visual CustomTkinter
│       ├── app.py                  # Janela principal e navegação lateral
│       ├── app_state.py            # Gerenciador de estado reativo
│       ├── theme.py                # Paleta de engenharia (Navy #0F2C59 / Cyan #0088CC)
│       ├── components/
│       │   ├── matplotlib_widget.py# Canvas Matplotlib integrado
│       │   └── reason_dialog.py    # Modal de justificativa de exclusão
│       └── views/
│           ├── import_summary_view.py       # Aba 1: Importação & Resumo
│           ├── outlier_detector_view.py     # Aba 2: Detecção de Outliers
│           ├── manual_curator_view.py       # Aba 3: Curadoria Manual
│           └── diagnostics_export_view.py   # Aba 4: Gráficos & Exportação
├── tests/                          # Suíte de testes unitários automatizados (pytest)
│   ├── test_loader.py
│   ├── test_outlier_detector.py
│   ├── test_regression.py
│   └── test_exporter.py
├── results/                        # Destino padrão das exportações
├── main.py                         # Ponto de entrada (GUI e CLI)
├── requirements.txt                # Dependências do projeto
└── README.md                       # Documentação técnica
```

---

## 📦 Instalação

1. Clone ou abra a pasta do repositório no terminal.
2. Certifique-se de que o Python 3.10 ou superior está instalado.
3. Instale as dependências:

```bash
pip install -r requirements.txt
```

---

## 💻 Como Usar

### Modo Interface Gráfica (Padrão)

Para abrir a aplicação gráfica moderna:

```bash
python main.py
```

#### Fluxo Recomendado de Trabalho para Técnicos:
1. **Aba 1 (Resumo):** Clique em *Selecionar Arquivo CSV* ou *Carregar calibration.csv*. Verifique a contagem de amostras e se há alertas de $P_1$ divergente.
2. **Aba 2 (Detector de Outliers):**
   - *Nível 1:* Selecione amostras para verificar o gráfico de perfil dos filtros ópticos. Observe se há leituras individuais com oscilação extrema.
   - *Nível 2:* Verifique amostras com resíduo padronizado elevado ($|r| > 2.5$) ou alta distância de Cook.
3. **Aba 3 (Curadoria Manual):** Inspecione as leituras da amostra. Se identificar medições com ruído óptico evidente, desmarque a checkbox e registre a justificativa técnica. Observe o impacto positivo instantâneo no $R^2$, $R^2_{cv}$ e RMSE!
4. **Aba 4 (Gráficos & Exportação):** Visualize o alinhamento na reta de identidade e o gráfico de resíduos. Selecione a opção desejada de exportação para alimentar o sensor no *NIRControl* e salve o *Relatório de Auditoria em Excel*.

---

### Modo Linha de Comando (CLI)

Ideal para rotinas automatizadas, pipelines de dados ou processamento em lote em servidores:

```bash
# Execução básica com relatório no terminal
python main.py --cli --file data/calibration.csv

# Execução com exportação automática de CSV limpo e Relatório Excel
python main.py --cli --file data/calibration.csv \
  --export-clean results/calibration_clean.csv --clean-mode all_valid \
  --export-audit results/relatorio_auditoria.xlsx
```

#### Opções da CLI:
- `--cli`: Ativa o modo terminal (não inicia a janela gráfica).
- `--file <caminho>`: Caminho do CSV de entrada (padrão: `data/calibration.csv`).
- `--z-threshold <float>`: Limiar do Z-score MAD intra-amostra (padrão: `3.0`).
- `--res-threshold <float>`: Limiar do resíduo padronizado inter-amostras (padrão: `2.5`).
- `--export-clean <caminho>`: Gera CSV no formato do NIRControl.
- `--clean-mode {all_valid, mean_consolidated, centroid_closest}`: Modo do CSV limpo.
- `--export-audit <caminho>`: Gera relatório completo em `.xlsx` ou `.csv`.

---

## 🧪 Testes Unitários

A aplicação conta com suíte completa de testes cobrindo o parser, a robustez do MAD, a regressão com LOOCV e os formatos de exportação:

```bash
pytest tests/ -v
```

---

## 📄 Licença e Atribuição

Desenvolvido para análise de sensores industriais NIR (Cefem / EDIT - NIROne).
Uso livre para fins industriais, laboratoriais e acadêmicos.
