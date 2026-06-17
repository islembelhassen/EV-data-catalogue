"""
EV Parts Data Catalogue — Application Dash
Simule une Databricks App pour le catalogue de données interne d'Emotors

Pour lancer : python app/catalogue_app.py

Onglet Data Products — une barre de recherche + filtres par tags qui interrogent la table catalogue_data_products en SQL à chaque frappe. Tu peux chercher "quality", filtrer par tag "certified", et voir uniquement les Data Products correspondants avec leurs métadonnées complètes.
Onglet Lineage — lit la table catalogue_lineage et dessine un graphe interactif Plotly qui montre visuellement comment les données ont voyagé depuis les CSV jusqu'au Data Product final. C'est la traçabilité — une exigence clé de la gouvernance data.
Onglet Consommation — lit consumption_logs, calcule des KPIs (nb total d'accès, utilisateurs actifs, durée moyenne des requêtes) et affiche des graphes de tendance. Ça permet au Data Steward de savoir quelles données sont les plus utilisées.
Onglet Demande d'accès — un formulaire Python (sans HTML brut) où un utilisateur remplit son nom, choisit un Data Product, explique pourquoi il en a besoin et pour combien de temps. Il simule un workflow d'approbation.

"""

import sqlite3
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from dash import Dash, html, dcc, Input, Output, State, callback_context
import json

DB_PATH = "data/catalogue.db"

# ---- Helpers DB ----
def get_db():
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

ALLOWED_TABLES = [
    "gold_parts_product",
    "gold_batches_product", 
    "gold_supplier_quality",
    "catalogue_data_products",
    "catalogue_lineage",
    "consumption_logs"
]

FORBIDDEN_KEYWORDS = [
    "drop", "delete", "insert", "update", "alter",
    "create", "truncate", "replace", "attach", "detach",
    "pragma", "--", ";--", "/*"
]


def query(sql, params=()):
    sql_lower = sql.lower().strip()

    # 1. Seulement des SELECT
    if not sql_lower.startswith("select"):
        raise ValueError(f"Requête non autorisée : seuls les SELECT sont permis.")

    # 2. Aucun mot-clé destructif
    for keyword in FORBIDDEN_KEYWORDS:
        if keyword in sql_lower:
            raise ValueError(f"Mot-clé interdit détecté : '{keyword}'")

    # 3. La table doit être dans la liste blanche
    table_mentionnee = any(t in sql_lower for t in ALLOWED_TABLES)
    if not table_mentionnee:
        raise ValueError("Table non autorisée.")

    with get_db() as conn:
        return pd.read_sql(sql, conn, params=list(params))

# ---- App ----
app = Dash(__name__, suppress_callback_exceptions=True)
app.title = "EV Data Catalogue — Emotors"

# ---- Styles ----
COLORS = {
    "bg":        "#F8F9FA",
    "sidebar":   "#1E1E2E",
    "card":      "#FFFFFF",
    "primary":   "#5C6BC0",
    "accent":    "#26C6DA",
    "text":      "#2D3748",
    "muted":     "#718096",
    "border":    "#E2E8F0",
    "critical":  "#FC8181",
    "high":      "#F6AD55",
    "standard":  "#68D391",
    "low":       "#90CDF4",
    "gold":      "#F6E05E",
    "silver":    "#CBD5E0",
    "bronze":    "#D6954A",
}

TAG_COLORS = {
    "critical":   "#FC8181", "sensitive":  "#F6AD55",
    "certified":  "#68D391", "inventory":  "#76E4F7",
    "quality":    "#B794F4", "production": "#FBB6CE",
    "supply_chain":"#90CDF4","procurement":"#FAF089",
    "kpi":        "#C6F6D5", "v1":         "#E2E8F0",
}

def tag_badge(tag):
    color = TAG_COLORS.get(tag.strip(), "#E2E8F0")
    return html.Span(tag.strip(), style={
        "background": color, "color": "#2D3748",
        "borderRadius": "12px", "padding": "2px 10px",
        "fontSize": "11px", "fontWeight": "600",
        "marginRight": "4px", "display": "inline-block"
    })

def crit_badge(level):
    colors = {"critical": COLORS["critical"], "high": COLORS["high"],
              "standard": COLORS["standard"], "low": COLORS["low"]}
    return html.Span(level.upper(), style={
        "background": colors.get(level, "#E2E8F0"), "color": "#2D3748",
        "borderRadius": "8px", "padding": "2px 10px",
        "fontSize": "11px", "fontWeight": "700"
    })

def card(children, style=None):
    base = {"background": COLORS["card"], "borderRadius": "12px",
            "padding": "20px", "marginBottom": "16px",
            "boxShadow": "0 1px 3px rgba(0,0,0,0.08)",
            "border": f"1px solid {COLORS['border']}"}
    if style:
        base.update(style)
    return html.Div(children, style=base)

# ---- LAYOUT ----
app.layout = html.Div([
    # Header
    html.Div([
        html.Div([
            html.Span("⚡", style={"fontSize": "24px", "marginRight": "10px"}),
            html.Span("EV Data Catalogue", style={"fontSize": "22px", "fontWeight": "700", "color": "white"}),
            html.Span(" — Emotors", style={"fontSize": "14px", "color": "#94A3B8", "marginLeft": "6px"}),
        ], style={"display": "flex", "alignItems": "center"}),
        html.Div("Data Platform · Governance · Discovery", style={"fontSize": "13px", "color": "#94A3B8"})
    ], style={
        "background": COLORS["sidebar"], "padding": "16px 28px",
        "display": "flex", "justifyContent": "space-between", "alignItems": "center"
    }),

    # Nav tabs
    html.Div([
        dcc.Tabs(id="tabs", value="catalogue", children=[
            dcc.Tab(label="📦 Data Products",  value="catalogue"),
            dcc.Tab(label="🔗 Lineage",        value="lineage"),
            dcc.Tab(label="📊 Consommation",   value="consumption"),
            dcc.Tab(label="🔐 Demande d'accès",value="access"),
            dcc.Tab(label="🔎 Explorer", value="explore"),
        ], style={"fontFamily": "system-ui"}),
    ], style={"background": COLORS["card"], "padding": "0 20px",
              "borderBottom": f"1px solid {COLORS['border']}"}),

    # Content
    html.Div(id="tab-content", style={
        "maxWidth": "1100px", "margin": "0 auto",
        "padding": "24px 16px", "fontFamily": "system-ui",
        "color": COLORS["text"]
    })

], style={"background": COLORS["bg"], "minHeight": "100vh"})


# ---- CALLBACKS ----
@app.callback(Output("tab-content", "children"), Input("tabs", "value"))
def render_tab(tab):
    if tab == "catalogue":
        return render_catalogue()
    elif tab == "lineage":
        return render_lineage()
    elif tab == "consumption":
        return render_consumption()
    elif tab == "access":
        return render_access()
    elif tab == "explore":
        return render_explorer()

# ==============================
# TAB 1 — DATA PRODUCTS CATALOGUE
# ==============================
def render_catalogue():
    products = query("SELECT * FROM catalogue_data_products")
    all_tags = sorted(set(
        t.strip()
        for tags in products["tags"]
        for t in tags.split(",")
    ))

    return html.Div([
        card([
            html.H3("🔍 Rechercher un Data Product", style={"margin": "0 0 16px"}),
            dcc.Input(
                id="search-input", type="text",
                placeholder="Nom, description, domaine...",
                debounce=True,
                style={"width": "100%", "padding": "10px 14px", "borderRadius": "8px",
                       "border": f"1px solid {COLORS['border']}", "fontSize": "14px",
                       "boxSizing": "border-box", "marginBottom": "12px"}
            ),
            html.Div([
                html.Label("Filtrer par tag :", style={"fontSize": "13px",
                           "color": COLORS["muted"], "marginRight": "8px"}),
                dcc.Dropdown(
                    id="tag-filter",
                    options=[{"label": t, "value": t} for t in all_tags],
                    multi=True, placeholder="Sélectionner des tags...",
                    style={"flex": "1", "fontSize": "13px"}
                )
            ], style={"display": "flex", "alignItems": "center"}),
        ]),
        html.Div(id="products-list")
    ])


@app.callback(
    Output("products-list", "children"),
    Input("search-input", "value"),
    Input("tag-filter", "value"),
)
def filter_products(search, tags):
    import json as _json
    products = query("SELECT * FROM catalogue_data_products")

    if search:
        s = search.lower()
        products = products[
            products["name"].str.lower().str.contains(s) |
            products["description"].str.lower().str.contains(s) |
            products["domain"].str.lower().str.contains(s)
        ]

    if tags:
        def has_tags(row_tags):
            row_list = [t.strip() for t in row_tags.split(",")]
            return any(t in row_list for t in tags)
        products = products[products["tags"].apply(has_tags)]

    if products.empty:
        return html.Div("Aucun Data Product trouvé.",
                        style={"color": COLORS["muted"], "padding": "20px"})

    cards = []
    for _, p in products.iterrows():
        access_color = {
            "public":       "#68D391",
            "restricted":   "#F6AD55",
            "confidential": "#FC8181"
        }.get(p["access_level"], "#CBD5E0")

        # Colonnes extraites automatiquement par le pipeline
        try:
            columns = _json.loads(p["columns_json"]) if "columns_json" in p and pd.notna(p["columns_json"]) else []
        except Exception:
            columns = []

        col_badges = html.Div(
            [html.Span(
                f"{c['name']} ({c['type']})",
                style={
                    "background": "#F1F5F9", "color": "#4A5568",
                    "borderRadius": "6px", "padding": "2px 8px",
                    "fontSize": "11px", "marginRight": "4px",
                    "marginBottom": "4px", "display": "inline-block",
                    "fontFamily": "monospace"
                }
             ) for c in columns],
            style={"marginTop": "8px"}
        ) if columns else html.Div()

        cards.append(card([
            # Header : nom + niveau d'accès
            html.Div([
                html.Div([
                    html.H3(p["name"], style={"margin": "0 0 4px", "fontSize": "17px"}),
                    html.Span(p["domain"], style={
                        "background": COLORS["primary"], "color": "white",
                        "borderRadius": "8px", "padding": "2px 10px",
                        "fontSize": "11px", "marginLeft": "10px"
                    })
                ], style={"display": "flex", "alignItems": "center"}),
                html.Span(p["access_level"].upper(), style={
                    "background": access_color, "color": "#2D3748",
                    "borderRadius": "8px", "padding": "2px 10px",
                    "fontSize": "11px", "fontWeight": "700"
                })
            ], style={"display": "flex", "justifyContent": "space-between",
                      "alignItems": "center", "marginBottom": "10px"}),

            # Description
            html.P(p["description"], style={
                "fontSize": "14px", "color": COLORS["muted"],
                "margin": "0 0 12px", "lineHeight": "1.6"
            }),

            # Stats techniques — row_count et column_count automatiques
            html.Div([
                html.Div([html.B("ID : "), p["product_id"]],
                         style={"fontSize": "13px", "marginRight": "20px"}),
                html.Div([html.B("Owner : "), p["owner"]],
                         style={"fontSize": "13px", "marginRight": "20px"}),
                html.Div([html.B("Lignes : "), f"{p['row_count']:,}"],
                         style={"fontSize": "13px", "marginRight": "20px"}),
                html.Div([html.B("Colonnes : "),
                          # column_count extrait automatiquement par extract_metadata()
                          str(int(p["column_count"])) if "column_count" in p and pd.notna(p.get("column_count")) else "—"],
                         style={"fontSize": "13px", "marginRight": "20px"}),
                html.Div([html.B("Table : "),
                          html.Code(p["source_table"], style={
                              "background": "#F1F5F9", "padding": "1px 6px",
                              "borderRadius": "4px", "fontSize": "12px"
                          })],
                         style={"fontSize": "13px"}),
            ], style={"display": "flex", "flexWrap": "wrap",
                      "gap": "8px", "marginBottom": "12px"}),

            # Tags
            html.Div([tag_badge(t) for t in p["tags"].split(",")]),

            # Colonnes automatiques — nouvelles dans cette version
            html.Details([
                html.Summary("Schéma des colonnes", style={
                    "fontSize": "13px", "color": COLORS["primary"],
                    "cursor": "pointer", "marginTop": "10px"
                }),
                col_badges
            ]) if columns else html.Div()
        ]))

    return cards

# ==============================
# TAB 2 — LINEAGE
# ==============================
def render_lineage():
    lineage = query("SELECT * FROM catalogue_lineage")
    products = query("SELECT product_id, name FROM catalogue_data_products")

    options = [{"label": f"{r['product_id']} — {r['name']}", "value": r["product_id"]} for _, r in products.iterrows()]

    return html.Div([
        card([
            html.H3("🔗 Lineage des Data Products", style={"margin": "0 0 16px"}),
            html.Label("Sélectionner un Data Product :", style={"fontSize": "13px", "color": COLORS["muted"]}),
            dcc.Dropdown(id="lineage-select", options=options, value=options[0]["value"],
                         style={"fontSize": "14px", "marginTop": "6px"})
        ]),
        html.Div(id="lineage-graph-container")
    ])


@app.callback(Output("lineage-graph-container", "children"), Input("lineage-select", "value"))
def show_lineage(product_id):
    lineage = query(
        "SELECT * FROM catalogue_lineage WHERE product_id = ?", (product_id,)
    )

    if lineage.empty:
        return html.Div("Aucun lineage trouvé pour ce Data Product.",
                        style={"color": COLORS["muted"], "padding": "20px"})

    nodes = list(set(lineage["source"].tolist() + lineage["target"].tolist()))

    def node_color(n):
        if n.startswith("CSV"):    return COLORS["bronze"]
        if n.startswith("bronze"): return COLORS["bronze"]
        if n.startswith("silver"): return COLORS["silver"]
        if n.startswith("gold"):   return COLORS["gold"]
        return COLORS["primary"]

    def node_x(n):
        if n.startswith("CSV"):    return 0.05
        if n.startswith("bronze"): return 0.3
        if n.startswith("silver"): return 0.6
        return 0.9

    def node_y(n):
        lst = [nd for nd in nodes if node_x(nd) == node_x(n)]
        return (lst.index(n) + 1) / (len(lst) + 1)

    # ← NOUVEAU : flèches avec tooltip "transform" au survol
    edge_x, edge_y, edge_hover = [], [], []
    for _, r in lineage.iterrows():
        sx, sy = node_x(r["source"]), node_y(r["source"])
        tx, ty = node_x(r["target"]), node_y(r["target"])
        mx, my = (sx + tx) / 2, (sy + ty) / 2   # point milieu pour le tooltip
        edge_x += [sx, mx, tx, None]
        edge_y += [sy, my, ty, None]

    # Trace invisible au milieu de chaque flèche pour afficher le tooltip transform
    mid_x, mid_y, mid_text = [], [], []
    for _, r in lineage.iterrows():
        sx, sy = node_x(r["source"]), node_y(r["source"])
        tx, ty = node_x(r["target"]), node_y(r["target"])
        mid_x.append((sx + tx) / 2)
        mid_y.append((sy + ty) / 2)
        # ← NOUVEAU : affiche transform + tracked_at dans le tooltip
        tracked = r["tracked_at"][:16] if pd.notna(r.get("tracked_at", None)) else ""
        mid_text.append(f"<b>{r['source']}</b> → <b>{r['target']}</b><br>"
                        f"🔧 {r['transform']}<br>"
                        f"🕐 {tracked}")

    fig = go.Figure()

    # Flèches
    fig.add_trace(go.Scatter(
        x=edge_x, y=edge_y, mode="lines",
        line=dict(color="#CBD5E0", width=2),
        hoverinfo="none"
    ))

    # ← NOUVEAU : points invisibles au milieu des flèches avec tooltip transform
    fig.add_trace(go.Scatter(
        x=mid_x, y=mid_y, mode="markers",
        marker=dict(size=12, color="rgba(0,0,0,0)"),  # invisible
        text=mid_text,
        hovertemplate="%{text}<extra></extra>",
        showlegend=False
    ))

    # Nœuds
    node_texts   = nodes
    node_hovers  = []
    for n in nodes:
        # ← NOUVEAU : tooltip sur les nœuds avec la couche
        if n.startswith("CSV"):    layer = "Source CSV"
        elif n.startswith("bronze"): layer = "Bronze — archive brute"
        elif n.startswith("silver"): layer = "Silver — données nettoyées"
        elif n.startswith("gold"):   layer = "Gold — Data Product final"
        else:                        layer = ""
        node_hovers.append(f"<b>{n}</b><br>{layer}")

    fig.add_trace(go.Scatter(
        x=[node_x(n) for n in nodes],
        y=[node_y(n) for n in nodes],
        mode="markers+text",
        marker=dict(
            size=24,
            color=[node_color(n) for n in nodes],
            line=dict(width=2, color="white")
        ),
        text=node_texts,
        textposition="middle right",
        hovertext=node_hovers,
        hovertemplate="%{hovertext}<extra></extra>",
        textfont=dict(size=12)
    ))

    # ← NOUVEAU : légende des couches + nb de transformations
    nb_transforms = len(lineage)
    for label, color, x in [
        ("CSV Source", COLORS["bronze"], 0.05),
        ("Bronze",     COLORS["bronze"], 0.3),
        ("Silver",     COLORS["silver"], 0.6),
        ("Gold",       COLORS["gold"],   0.9),
    ]:
        fig.add_annotation(x=x, y=-0.1, text=f"● {label}", showarrow=False,
                           font=dict(size=11, color=color),
                           xref="paper", yref="paper")

    fig.update_layout(
        showlegend=False, height=420,
        margin=dict(l=20, r=20, t=30, b=60),
        plot_bgcolor="white", paper_bgcolor="white",
        title=dict(
            # ← NOUVEAU : titre avec nb de transformations tracées
            text=f"{nb_transforms} transformations tracées automatiquement",
            font=dict(size=13, color="#718096"), x=0.5
        ),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.05, 1.3]),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
    )

    # ← NOUVEAU : tableau des transformations sous le graphe
    table_rows = []
    for _, r in lineage.iterrows():
        tracked = r["tracked_at"][:16] if pd.notna(r.get("tracked_at", "")) else "—"
        table_rows.append(html.Tr([
            html.Td(r["source"],    style={"padding": "6px 12px", "fontSize": "12px",
                                           "fontFamily": "monospace", "color": "#5C6BC0"}),
            html.Td("→",           style={"padding": "6px 4px",  "fontSize": "14px",
                                           "color": "#CBD5E0", "textAlign": "center"}),
            html.Td(r["target"],   style={"padding": "6px 12px", "fontSize": "12px",
                                           "fontFamily": "monospace", "color": "#5C6BC0"}),
            html.Td(r["transform"],style={"padding": "6px 12px", "fontSize": "12px",
                                           "color": "#718096"}),
            html.Td(tracked,       style={"padding": "6px 12px", "fontSize": "11px",
                                           "color": "#A0AEC0"}),
        ]))

    lineage_table = html.Table(
        [html.Tr([
            html.Th("Source",        style={"padding": "8px 12px", "background": "#EEF2FF",
                                            "fontSize": "12px", "fontWeight": "700",
                                            "borderBottom": "2px solid #C7D2FE"}),
            html.Th("",             style={"padding": "8px 4px",  "background": "#EEF2FF",
                                            "borderBottom": "2px solid #C7D2FE"}),
            html.Th("Target",       style={"padding": "8px 12px", "background": "#EEF2FF",
                                            "fontSize": "12px", "fontWeight": "700",
                                            "borderBottom": "2px solid #C7D2FE"}),
            html.Th("Transformation",style={"padding": "8px 12px","background": "#EEF2FF",
                                            "fontSize": "12px", "fontWeight": "700",
                                            "borderBottom": "2px solid #C7D2FE"}),
            html.Th("Tracé le",     style={"padding": "8px 12px", "background": "#EEF2FF",
                                            "fontSize": "12px", "fontWeight": "700",
                                            "borderBottom": "2px solid #C7D2FE"}),
        ])] + table_rows,
        style={"width": "100%", "borderCollapse": "collapse"}
    )

    return html.Div([
        card([dcc.Graph(figure=fig, config={"displayModeBar": False})]),
        # ← NOUVEAU : tableau détaillé sous le graphe
        card([
            html.H4("Détail des transformations", style={"margin": "0 0 12px"}),
            lineage_table
        ])
    ])

# ==============================
# TAB 3 — CONSOMMATION
# ==============================
def render_consumption():
    logs = query("SELECT * FROM consumption_logs")
    total = len(logs)
    tables = logs["table_name"].value_counts().reset_index()
    tables.columns = ["table", "count"]
    users = logs["user"].value_counts().reset_index()
    users.columns = ["user", "count"]

    fig_tables = px.bar(tables, x="count", y="table", orientation="h",
                        color="count", color_continuous_scale="Blues",
                        labels={"count": "Nb accès", "table": ""})
    fig_tables.update_layout(height=260, margin=dict(l=0,r=0,t=10,b=10),
                             showlegend=False, coloraxis_showscale=False,
                             plot_bgcolor="white", paper_bgcolor="white")

    fig_users = px.pie(users, names="user", values="count", hole=0.5,
                       color_discrete_sequence=px.colors.sequential.Blues_r)
    fig_users.update_layout(height=260, margin=dict(l=0,r=0,t=10,b=10),
                            showlegend=True, plot_bgcolor="white", paper_bgcolor="white")

    logs["access_date"] = pd.to_datetime(logs["access_date"], errors="coerce")
    logs = logs.dropna(subset=["access_date"])
    trend = logs.resample("W", on="access_date").size().reset_index()
    trend.columns = ["week", "accès"]
    fig_trend = px.line(trend, x="week", y="accès", markers=True,
                        color_discrete_sequence=[COLORS["primary"]])
    fig_trend.update_layout(height=220, margin=dict(l=0,r=0,t=10,b=10),
                            plot_bgcolor="white", paper_bgcolor="white")

    return html.Div([
        # KPIs
        html.Div([
            card([html.P("Total accès", style={"color": COLORS["muted"], "margin": "0", "fontSize": "13px"}),
                  html.H2(f"{total}", style={"margin": "4px 0 0", "color": COLORS["primary"]})],
                 style={"textAlign": "center", "flex": "1"}),
            card([html.P("Tables actives", style={"color": COLORS["muted"], "margin": "0", "fontSize": "13px"}),
                  html.H2(f"{logs['table_name'].nunique()}", style={"margin": "4px 0 0", "color": COLORS["primary"]})],
                 style={"textAlign": "center", "flex": "1"}),
            card([html.P("Utilisateurs", style={"color": COLORS["muted"], "margin": "0", "fontSize": "13px"}),
                  html.H2(f"{logs['user'].nunique()}", style={"margin": "4px 0 0", "color": COLORS["primary"]})],
                 style={"textAlign": "center", "flex": "1"}),
            card([html.P("Durée moy. (ms)", style={"color": COLORS["muted"], "margin": "0", "fontSize": "13px"}),
                  html.H2(f"{int(logs['duration_ms'].mean())}", style={"margin": "4px 0 0", "color": COLORS["primary"]})],
                 style={"textAlign": "center", "flex": "1"}),
        ], style={"display": "flex", "gap": "12px"}),

        html.Div([
            card([html.H4("Tables les plus accédées", style={"margin": "0 0 12px"}),
                  dcc.Graph(figure=fig_tables, config={"displayModeBar": False})],
                 style={"flex": "1"}),
            card([html.H4("Accès par utilisateur", style={"margin": "0 0 12px"}),
                  dcc.Graph(figure=fig_users, config={"displayModeBar": False})],
                 style={"flex": "1"}),
        ], style={"display": "flex", "gap": "12px"}),

        card([html.H4("Tendance hebdomadaire", style={"margin": "0 0 12px"}),
              dcc.Graph(figure=fig_trend, config={"displayModeBar": False})]),
    ])


# ==============================
# TAB 4 — DEMANDE D'ACCÈS
# ==============================
def render_access():
    products = query("SELECT product_id, name, access_level FROM catalogue_data_products")
    options = [{"label": f"{r['name']} ({r['access_level']})", "value": r["product_id"]} for _, r in products.iterrows()]

    return html.Div([
        card([
            html.H3("🔐 Demande d'accès à un Data Product", style={"margin": "0 0 20px"}),
            html.P("Remplissez ce formulaire pour demander l'accès à un Data Product restreint. La demande sera traitée par le Data Steward.",
                   style={"color": COLORS["muted"], "fontSize": "14px", "marginBottom": "20px"}),

            html.Div([
                html.Label("Data Product *", style={"fontWeight": "600", "fontSize": "13px"}),
                dcc.Dropdown(id="access-product", options=options, placeholder="Sélectionner un Data Product...",
                             style={"marginTop": "6px", "marginBottom": "16px"}),

                html.Label("Votre nom *", style={"fontWeight": "600", "fontSize": "13px"}),
                dcc.Input(id="access-name", type="text", placeholder="Prénom Nom",
                          style={"width": "100%", "padding": "10px", "marginTop": "6px", "marginBottom": "16px",
                                 "borderRadius": "8px", "border": f"1px solid {COLORS['border']}", "fontSize": "14px",
                                 "boxSizing": "border-box"}),

                html.Label("Motif de la demande *", style={"fontWeight": "600", "fontSize": "13px"}),
                dcc.Textarea(id="access-reason",
                             placeholder="Décrivez l'usage prévu (analyse, dashboard, ML, etc.)...",
                             style={"width": "100%", "padding": "10px", "marginTop": "6px", "marginBottom": "16px",
                                    "borderRadius": "8px", "border": f"1px solid {COLORS['border']}",
                                    "fontSize": "14px", "minHeight": "100px", "boxSizing": "border-box"}),

                html.Label("Durée d'accès souhaitée", style={"fontWeight": "600", "fontSize": "13px"}),
                dcc.RadioItems(id="access-duration",
                               options=["30 jours", "90 jours", "1 an", "Permanent"],
                               value="90 jours",
                               labelStyle={"display": "inline-block", "marginRight": "20px", "fontSize": "14px"},
                               style={"marginTop": "8px", "marginBottom": "20px"}),

                html.Button("📤 Soumettre la demande", id="access-submit",
                            style={"background": COLORS["primary"], "color": "white", "border": "none",
                                   "padding": "12px 28px", "borderRadius": "8px", "fontSize": "14px",
                                   "cursor": "pointer", "fontWeight": "600"}),
            ]),
            html.Div(id="access-confirm")
        ])
    ])


# ==============================
# TAB 4 — EXPLORER
# ==============================

def render_explorer():
    # Liste des tables Gold disponibles
    tables = ["gold_parts_product", "gold_batches_product", "gold_supplier_quality"]
    
    return html.Div([
        card([
            html.H3("🔎 Explorer un Data Product"),
            dcc.Dropdown(
                id="explore-table",
                options=[{"label": t, "value": t} for t in tables],
                value="gold_parts_product"
            ),
            dcc.Input(id="explore-limit", type="number", value=10,
                      placeholder="Nb de lignes", style={"marginLeft": "12px", "width": "80px"}),
        ]),
        html.Div(id="explore-output")
    ])

@app.callback(
    Output("explore-output", "children"),
    Input("explore-table", "value"),
    Input("explore-limit", "value"),
)



def show_table(table, limit):
    limit = limit or 10
    df = query(f"SELECT * FROM {table} LIMIT ?", (limit,))
    
    # Affichage en tableau HTML
    return card([
        html.P(f"{len(df)} lignes affichées", style={"color": "#718096", "fontSize": "13px"}),
        html.Table(
            # Header
            [html.Tr([html.Th(col, style={
                "background": "#EEF2FF", "padding": "8px 12px",
                "fontSize": "12px", "fontWeight": "700", "textAlign": "left",
                "borderBottom": "2px solid #C7D2FE"
            }) for col in df.columns])] +
            # Rows
            [html.Tr([
                html.Td(str(val), style={
                    "padding": "7px 12px", "fontSize": "13px",
                    "borderBottom": "1px solid #F1F5F9"
                }) for val in row
            ]) for row in df.values],
            style={"width": "100%", "borderCollapse": "collapse"}
        )
    ])



@app.callback(
    Output("access-confirm", "children"),
    Input("access-submit", "n_clicks"),
    State("access-product", "value"),
    State("access-name", "value"),
    State("access-reason", "value"),
    State("access-duration", "value"),
    prevent_initial_call=True
)
def submit_access(n, product, name, reason, duration):
    if not all([product, name, reason]):
        return html.Div("⚠️ Veuillez remplir tous les champs obligatoires.",
                        style={"color": COLORS["high"], "marginTop": "16px", "fontSize": "14px"})

    product_name = query("SELECT name FROM catalogue_data_products WHERE product_id=?", (product,))["name"].iloc[0]

    return html.Div([
        html.Hr(style={"margin": "20px 0", "borderColor": COLORS["border"]}),
        html.Div([
            html.Span("✅ ", style={"fontSize": "20px"}),
            html.Span("Demande soumise avec succès !", style={"fontWeight": "700", "fontSize": "15px", "color": "#276749"})
        ]),
        html.Div([
            html.P(f"📦 Data Product : {product_name}", style={"margin": "6px 0"}),
            html.P(f"👤 Demandeur : {name}", style={"margin": "6px 0"}),
            html.P(f"⏱️ Durée : {duration}", style={"margin": "6px 0"}),
            html.P("📬 Le Data Steward sera notifié et vous répondra sous 48h.", style={"color": COLORS["muted"]}),
        ], style={"background": "#F0FFF4", "border": "1px solid #9AE6B4",
                  "borderRadius": "8px", "padding": "14px", "marginTop": "12px", "fontSize": "14px"})
    ])


# ---- Lancement ----
if __name__ == "__main__":
    app.run(debug=True, port=8050)
