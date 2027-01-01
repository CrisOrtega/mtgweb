import os
import streamlit as st
from PIL import Image
import backend
from src.config.formats import FORMATS
import content_manager

st.set_page_config(
    page_title="The Fallen Community: Set Explorer & Deck Checker",
    page_icon="resources/fallen_community_icon.png",
    layout="wide"
)

# Custom CSS for Narrower Sidebar & Prominent Main Tabs
st.markdown("""
<style>
    /* Make sidebar narrower to give more space to main content */
    [data-testid="stSidebar"] {
        min-width: 270px !important;
        max-width: 280px !important;
    }
    
    /* Prominent Main Navigation Tabs */
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        gap: 10px;
        padding-bottom: 6px;
        margin-bottom: 20px;
    }

    [data-testid="stTabs"] button[data-baseweb="tab"] {
        font-size: 1.15rem !important;
        font-weight: 600 !important;
        padding: 10px 22px !important;
        border-radius: 8px 8px 0px 0px !important;
        background-color: #f0f2f6 !important;
        color: #31333F !important;
        border: 1px solid #d6d8db !important;
        border-bottom: none !important;
        box-shadow: 0px 1px 2px rgba(0, 0, 0, 0.05);
    }

    [data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
        background-color: #0e1117 !important;
        color: #ffffff !important;
        border-color: #0e1117 !important;
        box-shadow: 0px 3px 6px rgba(0, 0, 0, 0.15) !important;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def get_cached_data():
    return backend.load_all_sets()

cards_list, sets_dict = get_cached_data()

all_set_codes = sorted(list(sets_dict.keys()))
set_options = {code: f"{code} - {sets_dict[code]}" for code in all_set_codes}
all_rarities = ["common", "uncommon", "rare", "mythic"]

# Shared Application Header
col_icon, col_title, col_logo = st.columns([0.4, 3.6, 1])
with col_icon:
    if os.path.exists("resources/fallen_community_icon.png"):
        st.image("resources/fallen_community_icon.png", width=60)
with col_title:
    st.title("The Fallen Community: Set Explorer & Deck Checker")
with col_logo:
    st.image("resources/fallen_community.png", width=150)
st.markdown("Explore MTG sets from Ravnica blocks and surrounding expansions, inspect card details and oracle text, and validate deck legality with custom rules (e.g., Peasant, Pauper, Block constructed).")

def update_format_state():
    selected_fmt = st.session_state.get("global_format", "General")
    fmt_data = FORMATS.get(selected_fmt, FORMATS["General"])
    
    if fmt_data["sets"] is None:
        st.session_state["nav_set_codes"] = []
        st.session_state["checker_set_codes"] = all_set_codes
    else:
        st.session_state["nav_set_codes"] = list(fmt_data["sets"])
        st.session_state["checker_set_codes"] = list(fmt_data["sets"])
        
    if fmt_data["rarities"] is None or "all" in fmt_data["rarities"]:
        st.session_state["nav_rarities"] = []
        st.session_state["checker_rarities"] = list(all_rarities)
    else:
        st.session_state["nav_rarities"] = list(fmt_data["rarities"])
        st.session_state["checker_rarities"] = list(fmt_data["rarities"])

if "global_format" not in st.session_state:
    st.session_state["global_format"] = "General"
    update_format_state()

col_fmt1, _ = st.columns([1, 1])
with col_fmt1:
    selected_fmt_name = st.selectbox(
        "Select a format",
        options=list(FORMATS.keys()),
        key="global_format",
        on_change=update_format_state,
        help="Select a format to automatically configure allowed sets and rarities across all tabs."
    )

st.divider()

# Language selector in sidebar
st.sidebar.header("🌐 Language / Idioma")
app_lang = st.sidebar.selectbox(
    "Select Language",
    options=["es", "en"],
    format_func=lambda x: "Español 🇪🇸" if x == "es" else "English 🇬🇧",
    key="app_lang"
)

tab_know, tab_navigator, tab_checker = st.tabs(["📖 Know the Format", "📚 Card Navigator", "⚔️ Deck Checker"])

with tab_know:
    st.header("📖 Know the Format")
    current_fmt = st.session_state.get("global_format", "General")
    current_lang = st.session_state.get("app_lang", "es")
    markdown_content = content_manager.load_format_content(current_fmt, current_lang)
    st.markdown(markdown_content, unsafe_allow_html=True)

with tab_navigator:
    st.header("Card Navigator")
    
    st.sidebar.header("🔍 Filter Options")
    
    unique_only = st.sidebar.checkbox("Show unique cards only (group printings)", value=False)
    
    selected_set_codes = st.sidebar.multiselect(
        "Select Sets",
        options=all_set_codes,
        format_func=lambda x: set_options[x],
        key="nav_set_codes"
    )
    
    selected_rarities = st.sidebar.multiselect(
        "Rarity",
        options=all_rarities,
        format_func=lambda x: x.capitalize(),
        key="nav_rarities"
    )
    
    color_options = ["W", "U", "B", "R", "G", "Colorless"]
    selected_colors = st.sidebar.multiselect(
        "Colors",
        options=color_options,
        default=[]
    )
    color_match_type = st.sidebar.radio("Color Match Mode", options=["Contains", "Exact match"], index=0)
    
    min_mv, max_mv = st.sidebar.slider("Mana Value (MV)", 0, 16, (0, 16))
    
    card_type_query = st.sidebar.text_input("Card Type (e.g., Creature, Instant)")
    
    search_query = st.sidebar.text_input("Card Name or Oracle Text search")
    
    all_card_names = sorted(list(set(c["name"] for c in cards_list)))
    selected_card_names = st.sidebar.multiselect(
        "Specific Card Names",
        options=all_card_names,
        default=[]
    )
    
    filtered_cards = backend.filter_cards(
        cards_list=cards_list,
        sets=selected_set_codes if selected_set_codes else None,
        rarities=selected_rarities if selected_rarities else None,
        colors=selected_colors if selected_colors else None,
        color_match_type=color_match_type,
        card_type=card_type_query if card_type_query else None,
        mana_value_range=(min_mv, max_mv),
        search_query=search_query if search_query else None,
        selected_card_names=selected_card_names if selected_card_names else None,
        unique_only=unique_only
    )
    
    st.subheader(f"Matching Cards: {len(filtered_cards)}")

    if not filtered_cards:
        st.info("No cards match your filter criteria. Try broadening your search filters in the sidebar.")
    else:
        cards_per_page = 20
        total_pages = max(1, (len(filtered_cards) + cards_per_page - 1) // cards_per_page)
        
        col_p1, col_p2, col_p3 = st.columns([2, 2, 6])
        with col_p1:
            page_num = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1)
        with col_p2:
            st.markdown(f"**Page {page_num} of {total_pages}** (Showing up to {cards_per_page} cards)")
            
        start_idx = (page_num - 1) * cards_per_page
        end_idx = min(start_idx + cards_per_page, len(filtered_cards))
        page_cards = filtered_cards[start_idx:end_idx]
        
        cols_per_row = 4
        for row_start in range(0, len(page_cards), cols_per_row):
            row_cards = page_cards[row_start:row_start + cols_per_row]
            cols = st.columns(cols_per_row)
            for idx, card in enumerate(row_cards):
                with cols[idx]:
                    scryfall_id = card.get("scryfallId")
                    image_path = backend.get_card_image(scryfall_id) if scryfall_id else None
                    
                    if image_path and os.path.exists(image_path):
                        st.image(image_path, width="stretch")
                    else:
                        st.markdown(f"🖼️ *Image unavailable*")
                        
                    st.markdown(f"**{card['name']}**")
                    st.caption(f"Set: `{card['setCode']}` | Rarity: `{card['rarity'].capitalize()}`")
                    st.caption(f"Cost: `{card['manaCost'] or 'None'}` (MV: {int(card['manaValue'])})")
                    
                    if unique_only and "all_sets" in card:
                        sets_str = ", ".join(card["all_sets"])
                        st.caption(f"Printings: {sets_str}")
                        
                    with st.expander("Oracle Text & Type"):
                        st.markdown(f"**Type:** {card['type']}")
                        st.markdown(f"**Text:**\n{card['text'] or 'None'}")


with tab_checker:
    st.header("Deck Legality Checker")
    st.markdown("Paste your decklist below and configure legality rules to validate your deck.")
    
    col_input, col_report = st.columns([4, 6])
    
    with col_input:
        sample_deck = """4 Azorius Charm
4 Supreme Verdict
3 Sphinx's Revelation
4 Detention Sphere
4 Hallowed Fountain
4 Glacial Fortress
4 Island
4 Plains
// Sideboard
2 Negate
2 Rest in Peace
2 Supreme Verdict"""
        
        deck_text = st.text_area("Decklist Text", value=sample_deck, height=300, help="Format: <quantity> <card name>. Sideboard separated by // Sideboard or similar.")
        
        legal_sets_selected = st.multiselect(
            "Legal Sets",
            options=all_set_codes,
            format_func=lambda x: set_options[x],
            key="checker_set_codes"
        )
        
        allowed_rarities_selected = st.multiselect(
            "Allowed Rarities",
            options=all_rarities,
            format_func=lambda x: x.capitalize(),
            key="checker_rarities"
        )
        
        enable_max_uncommons = st.checkbox("Limit total uncommons?", value=False)
        max_uncommons_limit = st.number_input("Max Uncommons count", min_value=0, value=10, step=1) if enable_max_uncommons else None
        
        max_copies_limit = st.number_input("Max copies per card (ignoring basic lands)", min_value=1, max_value=99, value=4, step=1)
        
        check_button = st.button("🚀 Check Legality", type="primary", use_container_width=True)


    with col_report:
        if check_button:
            if not deck_text.strip():
                st.warning("Please enter a decklist in the text area.")
            elif not legal_sets_selected:
                st.error("Please select at least one legal set.")
            else:
                report = backend.check_deck_legality(
                    deck_text=deck_text,
                    cards_list=cards_list,
                    legal_sets=legal_sets_selected,
                    allowed_rarities=allowed_rarities_selected,
                    max_uncommons=max_uncommons_limit,
                    max_copies=int(max_copies_limit)
                )
                
                if report["is_legal"]:
                    st.success("🟢 DECK IS LEGAL")
                else:
                    st.error("🔴 DECK IS ILLEGAL")
                    
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total Cards", report["total_cards"])
                m2.metric("Mainboard", report["total_mainboard"])
                m3.metric("Sideboard", report["total_sideboard"])
                m4.metric("Uncommons", f"{report['total_uncommons']}" + (f" / {max_uncommons_limit}" if max_uncommons_limit is not None else ""))
                
                st.markdown("### Per-Card Breakdown")
                
                items = report["report_items"]
                if items:
                    import pandas as pd
                    df_report = pd.DataFrame(items)
                    cols_order = ["quantity", "card_name", "status", "rarity", "legal_printings", "reason"]
                    df_report = df_report[[c for c in cols_order if c in df_report.columns]]
                    df_report.columns = ["Qty", "Card Name", "Status", "Rarity", "Legal Printings", "Reason / Issue"]
                    
                    def color_status(val):
                        color = 'green' if val == 'Legal' else 'red'
                        return f'color: {color}; font-weight: bold;'
                        
                    st.dataframe(
                        df_report.style.map(color_status, subset=['Status']),
                        use_container_width=True,
                        hide_index=True
                    )
        else:
            st.info("👈 Configure your decklist and rules on the left, then click **Check Legality**.")

