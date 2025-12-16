import streamlit as st
import pandas as pd
import plotly.express as px
import os
import re

# --- 1. CONFIGURAÇÃO E UTILITÁRIOS ---
st.set_page_config(
    page_title="AutomaDados | CX Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

def limpar_nome_arquivo(nome):
    """Normaliza nomes para buscar o arquivo de áudio correto"""
    nome = re.sub(r'[^\w\s-]', '', nome).strip().lower()
    return re.sub(r'[-\s]+', '_', nome)

# --- 2. ESTILO CSS PREMIUM (DARK MODE) ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Cards de KPI */
    div[data-testid="metric-container"] {
        background-color: #1e2129;
        border: 1px solid #2d313a;
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        transition: transform 0.2s;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-2px);
        border-color: #FF6600;
    }

    [data-testid="stMetricValue"] { font-size: 32px; font-weight: 700; color: #ffffff; }
    [data-testid="stMetricLabel"] { font-size: 14px; font-weight: 500; color: #9ca3af; }

    /* Container de Texto IA */
    .ia-card {
        background-color: #161920;
        border-left: 4px solid #FF6600;
        padding: 20px;
        border-radius: 8px;
        margin-bottom: 20px;
        line-height: 1.6;
        color: #e5e7eb;
    }

    /* Sidebar e Logo */
    section[data-testid="stSidebar"] { background-color: #111317; border-right: 1px solid #2d313a; }
    .logo-text { font-size: 24px; font-weight: 800; margin-bottom: 30px; color: white; }
    .accent { color: #FF6600; }
    
    /* Ajuste de Botões */
    .stLinkButton { width: 100%; }
    </style>
    """, unsafe_allow_html=True)

# --- 3. CARREGAMENTO DE DADOS (ETL PRONTO) ---
@st.cache_data
def load_data():
    try:
        # Carrega o CSV que já foi limpo e validado pelo script estatístico
        df = pd.read_csv("base_conhecimento_limpa.csv")
        
        # Opcional: Carregar relatórios de IA se estiverem em outro arquivo
        # Se os textos da IA estiverem no mesmo CSV, ajuste aqui.
        # Assumindo que você manteve o arquivo separado para os textos longos:
        if os.path.exists("relatorios_estrategicos_ia.csv"):
            df_ia = pd.read_csv("relatorios_estrategicos_ia.csv")
        else:
            df_ia = pd.DataFrame() # Fallback

        # Tratamento visual simples
        if 'assunto_curto' in df.columns:
            df['assunto_curto'] = df['assunto_curto'].apply(
                lambda x: str(x).replace('_', ' ').title()
            )
            
        return df_ia, df
    except FileNotFoundError:
        return pd.DataFrame(), pd.DataFrame()

df_ia, df_metrics = load_data()

# --- 4. SIDEBAR ---
with st.sidebar:
    st.markdown('<div class="logo-text">Automa<span class="accent">Dados</span>.</div>', unsafe_allow_html=True)
    
    if not df_metrics.empty:
        st.caption("SELEÇÃO DE CONTEXTO")
        
        # --- FIX: INICIO DO PATCH DE FILTRAGEM ---
        # Lógica: Cruzar dados existentes com relatórios existentes.
        cats_metrics = set(df_metrics['categoria'].unique())
        
        if not df_ia.empty and 'categoria' in df_ia.columns:
            # Pega apenas categorias que realmente têm texto no CSV da IA
            cats_ia = set(df_ia['categoria'].dropna().unique())
            # Intersecção: Mantém apenas o que existe nos DOIS lugares
            options = sorted(list(cats_metrics & cats_ia))
        else:
            # Se não tiver arquivo de IA, a intersecção é vazia (evita mostrar opção vazia)
            options = []
            
        if not options:
            st.error("Nenhuma categoria possui relatório de IA gerado.")
            st.stop()
        # --- FIX: FIM DO PATCH ---

        selected_cat = st.selectbox("Categoria:", options, label_visibility="collapsed")
        
        st.write("")
        st.caption("FILTROS DE ESTATÍSTICA")
        # Filtra opções de confiança baseadas na categoria selecionada para ser mais dinâmico
        opcoes_confianca = sorted(df_metrics['nivel_confianca'].unique())
        filtro_confianca = st.multiselect(
            "Validação Estatística:",
            options=opcoes_confianca,
            default=[x for x in opcoes_confianca if "🟢" in x or "🟡" in x], # Padrão: Esconde Ruído
            label_visibility="collapsed"
        )
    else:
        selected_cat = None
        filtro_confianca = []
        st.error("⚠️ Arquivo 'base_conhecimento_limpa.csv' não encontrado.")

    st.markdown("---")
    st.markdown("#### 📺 Sobre o Projeto")
    st.info("Stack: Scikit-Learn (Classificação) + BERTopic (Clusterização) + Statsmodels (Validação) + Gemini 2.5 (Insights).")
    st.link_button("▶ Ver Vídeo", "https://automadados.com.br")
    st.divider()
    st.caption("Tech Lead: **Janderson Teixeira**")

# --- 5. DASHBOARD PRINCIPAL ---
if selected_cat:
    # --- FILTRAGEM ---
    df_cat = df_metrics[df_metrics['categoria'] == selected_cat]
    
    if filtro_confianca:
        df_filtered = df_cat[df_cat['nivel_confianca'].isin(filtro_confianca)]
    else:
        df_filtered = df_cat.copy()

    df_filtered = df_filtered.sort_values('qtd_reclamacoes', ascending=False)
    
    # Busca Texto da IA (Se disponível)
    report_text = "Relatório de IA em processamento..."
    if not df_ia.empty:
        text_row = df_ia[df_ia['categoria'] == selected_cat]
        if not text_row.empty:
            report_text = text_row['relatorio_ia'].values[0]

    # --- CABEÇALHO ---
    st.title(f"{selected_cat.replace('_', ' ').title()}")
    
    # Aviso Técnico (Profissional)
    st.markdown(f"""
    <div style="background-color: #1E1E1E; border-left: 5px solid #ffbd45; padding: 15px; border-radius: 5px; margin-bottom: 25px;">
        <strong style="color: #ffbd45;">⚡ Escopo da Análise:</strong>
        <span style="color: #D1D5DB; font-size: 14px;">
             Análise processada sobre o dataset público <em>Olist</em>. 
             A métrica <strong>'Confiança'</strong> é calculada via Erro Relativo (CV) e Intervalos de Confiança (95%), 
             eliminando ruídos estatísticos e focando em ofensores reais do CX.
        </span>
    </div>
    """, unsafe_allow_html=True)

    if df_filtered.empty:
        st.warning(f"⚠️ Sem dados estatisticamente relevantes para os filtros selecionados em **{selected_cat}**.")
        st.stop()

    # --- KPIs ---
    col1, col2, col3, col4 = st.columns(4)
    
    top_issue = df_filtered.iloc[0]
    total_vol = df_filtered['qtd_reclamacoes'].sum() # Volume do filtro atual
    
    # Share of Voice (Quanto o Top 1 representa da dor total da categoria)
    total_cat = df_cat['qtd_reclamacoes'].sum()
    share = (top_issue['qtd_reclamacoes'] / total_cat) * 100
    
    with col1: st.metric("Volume Analisado (Filtro)", f"{total_vol}")
    with col2: st.metric("Principal Ofensor", f"{top_issue['qtd_reclamacoes']}", delta="Reviews")
    with col3: st.metric("Impacto na Categoria", f"{share:.1f}%", delta_color="off")
    with col4:
        # Tratamento da String de Confiança (Ex: "🟢 Alta (Estatística Sólida)")
        texto_full = top_issue['nivel_confianca']
        if "(" in texto_full:
            status, motivo = texto_full.split("(")
            motivo = motivo.replace(")", "")
        else:
            status = texto_full
            motivo = "Verificado"

        st.metric(
            label="Validação Estatística", 
            value=status.strip(), 
            delta=motivo,
            delta_color="off"
        )

    st.markdown("---")

    # --- ÁREA VISUAL ---
    col_left, col_right = st.columns([1, 1.3], gap="large")

    with col_left:
        st.subheader("🧠 Diagnóstico & Tática")
        
        # Player de Áudio (Se existir)
        nome_arquivo_audio = f"audio_{limpar_nome_arquivo(selected_cat)}.mp3"
        caminho_audio = os.path.join("audios_ia", nome_arquivo_audio)
        
        if os.path.exists(caminho_audio):
            st.audio(caminho_audio, format="audio/mp3")
        
        st.markdown(f'<div class="ia-card">{report_text}</div>', unsafe_allow_html=True)

    with col_right:
        st.subheader("📊 Matriz de Ofensores")
        
        # Gráfico Otimizado
        fig = px.bar(
            df_filtered.head(10).sort_values('qtd_reclamacoes', ascending=True),
            x='qtd_reclamacoes',
            y='assunto_curto',
            orientation='h',
            text='qtd_reclamacoes',
            color='qtd_reclamacoes',
            color_continuous_scale='Oranges',
        )
        
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            xaxis_title=None,
            yaxis_title=None,
            showlegend=False,
            height=550,
            font=dict(family="Inter", size=12, color="#cecece"),
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis=dict(automargin=True)
        )
        fig.update_traces(textposition='outside', marker_line_width=0)
        fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#333', zeroline=False)
        
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

    # --- TABELA DE EVIDÊNCIAS ---
    st.write("")
    with st.expander("🔎 Auditoria: Dados Brutos & Evidências"):
        st.dataframe(
            df_filtered[['assunto_curto', 'qtd_reclamacoes', 'nivel_confianca', 'exemplos_reais']],
            column_config={
                "assunto_curto": "Tópico (Cluster)",
                "qtd_reclamacoes": st.column_config.NumberColumn("Vol.", format="%d"),
                "nivel_confianca": "Confiança",
                "exemplos_reais": "Amostra do Cliente"
            },
            hide_index=True,
            use_container_width=True
        )

else:
    st.info("👈 Selecione uma categoria para iniciar a análise.")