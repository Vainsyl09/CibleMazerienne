import streamlit as st
import pandas as pd
import os
from datetime import datetime

# --- 1. CONFIGURATION & STYLE ---
st.set_page_config(page_title="La Cible Mazérienne", layout="wide", page_icon="🎯")

# --- 2. AFFICHAGE DU LOGO ---
if os.path.exists("logo.png"):
    st.sidebar.image("logo.png", use_container_width=True)
else:
    st.sidebar.header("🎯 La Cible Mazérienne")

# --- 3. STYLE CSS (Couleurs des boutons) ---
st.markdown("""
    <style>
    div.stButton > button[kind="primary"] { background-color: #28a745 !important; color: white !important; border-radius: 8px; font-weight: bold; height: 60px; }
    div.stButton > button:disabled { background-color: #dc3545 !important; color: white !important; opacity: 1 !important; border-radius: 8px; height: 60px; }
    .stat-box { padding: 15px; border-radius: 10px; border: 1px solid #ddd; background-color: #f9f9f9; text-align: center; }
    </style>
    """, unsafe_allow_html=True)

# --- 4. FONCTIONS DE DONNÉES ---
def load_data(file):
    if not os.path.exists(file):
        if file == 'sessions.csv':
            return pd.DataFrame(columns=['id', 'date', 'heure_debut', 'heure_fin', 'type', 'places_max', 'ouvert_par'])
        else:
            return pd.DataFrame(columns=['session_id', 'nom_tireur', 'licence', 'poste', 'present', 
                                       'tir_controle', 'form_init_10m', 'rssma', 'form_init_25m', 'cible_couleur', 'qcm'])
    return pd.read_csv(file)

def format_date_fr(val):
    try:
        dt = pd.to_datetime(val)
        jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        mois = ["janv.", "févr.", "mars", "avril", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
        return f"{jours[dt.weekday()]} {dt.day} {mois[dt.month-1]} {dt.year}"
    except: return str(val)

# --- 5. LOGIQUE ---
menu = st.sidebar.selectbox("Menu :", ["Espace Tireur", "Espace Responsable"])

if menu == "Espace Tireur":
    st.header("🏹 Réservation d'un poste de Tir")
    df_s, df_i = load_data('sessions.csv'), load_data('inscriptions.csv')
    
    if df_s.empty:
        st.info("Aucune séance n'est ouverte.")
    else:
        options = {row['id']: f"{format_date_fr(row['date'])} | {row['heure_debut']} ({row['type']})" for _, row in df_s.iterrows()}
        s_id = st.selectbox("Sélectionnez la séance :", options.keys(), format_func=lambda x: options.get(x))
        
        info = df_s[df_s['id'] == s_id].iloc[0]
        st.warning(f"👤 Responsable : **{info['ouvert_par']}**")
        
        c1, c2 = st.columns(2)
        nom, lic = c1.text_input("NOM & Prénom").upper().strip(), c2.text_input("N° Licence").strip()

        occupes = df_i[df_i['session_id'] == s_id]['poste'].tolist() if not df_i.empty else []
        
        st.subheader("📍 Postes de tir (Vert = Libre)")
        for i in range(0, int(info['places_max']), 5):
            cols = st.columns(5)
            for j in range(5):
                p_n = i + j + 1
                if p_n <= int(info['places_max']):
                    if p_n in occupes:
                        cols[j].button(f"P{p_n}\nOCCUPÉ", key=f"u_{s_id}_{p_n}", disabled=True, use_container_width=True)
                    else:
                        if cols[j].button(f"P{p_n}\nLIBRE", key=f"u_{s_id}_{p_n}", use_container_width=True, type="primary"):
                            if nom and lic:
                                if not df_i[(df_i['session_id'] == s_id) & ((df_i['licence'] == lic) | (df_i['nom_tireur'] == nom))].empty:
                                    st.error("❌ Déjà inscrit !")
                                else:
                                    new_line = pd.DataFrame([[int(s_id), nom, lic, p_n, False, False, False, False, False, False, False]], columns=df_i.columns)
                                    pd.concat([df_i, new_line], ignore_index=True).to_csv('inscriptions.csv', index=False)
                                    st.rerun()
                            else: st.error("⚠️ Saisissez Nom et Licence.")

else:
    st.header("⚙️ Administration")
    if st.sidebar.text_input("Code CAC", type="password") == "MIAOU":
        t1, t2, t3 = st.tabs(["➕ Gestion Séances", "📊 Pointage & Stats", "💾 Export"])
        
        with t1:
            st.subheader("Ouvrir une séance")
            with st.form("new_s"):
                d = st.date_input("Date")
                c1, c2, c3 = st.columns(3)
                hd, hf, tp = c1.time_input("Début"), c2.time_input("Fin"), c3.selectbox("Stand", ["10m COTE A", "10m COTE B", "SESSION 25m", "SESSION POUDRE NOIRE","COMPETITION 10m", " COMPETITION 25m", "TRAVAUX"])
                pm, res = st.number_input("Postes", 1, 30, 10), st.text_input("Responsable")
                if st.form_submit_button("CRÉER"):
                    df_s = load_data('sessions.csv')
                    nid = int(df_s['id'].max() + 1) if not df_s.empty else 1
                    nr = pd.DataFrame([[nid, d.isoformat(), hd.strftime("%H:%M"), hf.strftime("%H:%M"), tp, pm, res]], columns=df_s.columns)
                    pd.concat([df_s, nr], ignore_index=True).to_csv('sessions.csv', index=False)
                    st.rerun()
            
            st.divider()
            st.subheader("📥 Importer un calendrier")
            f_imp = st.file_uploader("Fichier CSV", type="csv")
            if f_imp and st.button("Lancer l'import"):
                imp = pd.read_csv(f_imp)
                df_s = load_data('sessions.csv')
                sid = int(df_s['id'].max() + 1) if not df_s.empty else 1
                if 'id' not in imp.columns: imp.insert(0, 'id', range(sid, sid + len(imp)))
                pd.concat([df_s, imp], ignore_index=True).to_csv('sessions.csv', index=False)
                st.success("Importé !"); st.rerun()

            st.divider()
            st.subheader("🗑️ Supprimer une séance")
            df_s = load_data('sessions.csv')
            for idx, r in df_s.iterrows():
                c1, c2 = st.columns([5, 1])
                c1.write(f"📅 {format_date_fr(r['date'])} - {r['type']}")
                if c2.button("Supprimer", key=f"ds_{r['id']}"):
                    df_s.drop(idx).to_csv('sessions.csv', index=False)
                    st.rerun()

        with t2:
            df_s, df_i = load_data('sessions.csv'), load_data('inscriptions.csv')
            if not df_s.empty:
                sel_id = st.selectbox("Séance :", df_s['id'].tolist(), format_func=lambda x: format_date_fr(df_s[df_s['id']==x].iloc[0]['date']), key="as_p")
                ins = df_i[df_i['session_id'] == sel_id].sort_values('poste')
                
                # --- BLOC STATISTIQUES ---
                st.subheader("📊 Statistiques de la séance")
                s_cols = st.columns(7)
                labels = ["Présents", "TC", "Form Init 10m", "RSSMA", "form Init 25m","Cible Couleur", "QCM"]
                db_cols = ["present", "tir_controle", "form_init_10m", "rssma", "form_init_25m","cible_couleur", "qcm"]
                for i, col_name in enumerate(db_cols):
                    count = int(ins[col_name].sum()) if not ins.empty else 0
                    s_cols[i].metric(labels[i], count)
                
                # --- TABLEAU DE POINTAGE ---
                st.write("---")
                if not ins.empty:
                    # En-tête
                    h = st.columns([0.5, 2, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5])
                    for i, t in enumerate(["P", "Nom", "Présent", "TC", "Form initiale 10m", "RSSMA", "Form initiale 25", "Cible Couleur", "QC", "X"]):
                        h[i].write(f"**{t}**")

                    for idx in ins.index:
                        row = df_i.loc[idx]
                        c = st.columns([0.5, 2, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5])
                        c[0].write(f"P{row['poste']}")
                        c[1].write(row['nom_tireur'])
                        
                        # Les 7 colonnes de pointage
                        nv = [c[i+2].checkbox("", value=bool(row[df_i.columns[i+4]]), key=f"k_{sel_id}_{row['poste']}_{i}") for i in range(7)]
                        
                        # Suppression tireur
                        if c[9].button("🗑️", key=f"dt_{idx}"):
                            df_i.drop(idx).to_csv('inscriptions.csv', index=False); st.rerun()
                        
                        # Sauvegarde auto
                        if nv != row[4:11].tolist():
                            df_i.loc[idx, df_i.columns[4:11]] = nv
                            df_i.to_csv('inscriptions.csv', index=False); st.rerun()
                else:
                    st.info("Aucun tireur inscrit pour le moment.")

        with t3:
            st.subheader("💾 Exportation")
            df_s, df_i = load_data('sessions.csv'), load_data('inscriptions.csv')
            if not df_i.empty:
                full = pd.merge(df_i, df_s[['id', 'date', 'type', 'ouvert_par']], left_on='session_id', right_on='id')
                st.download_button("📥 Télécharger Archives (CSV)", full.to_csv(index=False).encode('utf-8-sig'), "archives_mazerienne.csv", "text/csv")