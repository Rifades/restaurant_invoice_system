import streamlit as st
import pandas as pd
from fpdf import FPDF
import base64
from datetime import datetime

# --- 1. INITIALIZE SESSION STATE 🛠️ ---
if 'menu_df' not in st.session_state:
    data = {'Item': ['burger', 'pizza', 'fries'], 'Price': [190, 290, 100]}
    st.session_state.menu_df = pd.DataFrame(data)

if 'cart_df' not in st.session_state:
    st.session_state.cart_df = pd.DataFrame(columns=['Item', 'Price', 'Qty', 'Total'])

# State for the "Last Finalized Bill" (to show the copy)
if 'last_bill_df' not in st.session_state: st.session_state.last_bill_df = None
if 'last_bill_total' not in st.session_state: st.session_state.last_bill_total = 0

# Widget Keys
if 'name_in' not in st.session_state: st.session_state.name_in = ""
if 'price_in' not in st.session_state: st.session_state.price_in = 0
if 'cart_item_in' not in st.session_state: st.session_state.cart_item_in = None
if 'cart_qty_in' not in st.session_state: st.session_state.cart_qty_in = 1

# Messages
if 'status_msg' not in st.session_state: st.session_state.status_msg = None
if 'cart_msg' not in st.session_state: st.session_state.cart_msg = None


# --- 2. PDF GENERATOR FUNCTION 📄 ---
def create_pdf(df, total):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    # Header
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(200, 10, txt="INVOICE RECEIPT", ln=True, align='C')
    pdf.set_font("Arial", size=10)
    pdf.cell(200, 10, txt=f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True, align='C')
    pdf.ln(10)
    
    # Table Header
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(80, 10, "Item", 1)
    pdf.cell(30, 10, "Price", 1)
    pdf.cell(30, 10, "Qty", 1)
    pdf.cell(40, 10, "Total", 1)
    pdf.ln()
    
    # Table Body
    pdf.set_font("Arial", size=12)
    for index, row in df.iterrows():
        pdf.cell(80, 10, str(row['Item']).title(), 1)
        pdf.cell(30, 10, str(row['Price']), 1)
        pdf.cell(30, 10, str(row['Qty']), 1)
        pdf.cell(40, 10, str(row['Total']), 1)
        pdf.ln()
        
    # Total
    pdf.ln(5)
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(140, 10, "Grand Total:", 0, 0, 'R')
    pdf.cell(40, 10, str(total), 0, 1, 'C')
    
    return pdf.output(dest='S').encode('latin-1')


# --- 3. CALLBACK FUNCTIONS 📞 ---
def add_menu_item_callback():
    name = st.session_state.name_in.strip().lower()
    price = st.session_state.price_in
    if not name:
        st.session_state.status_msg = ("warning", "⚠️ Please enter a name.")
    elif not name.replace(' ', '').isalpha():
        st.session_state.status_msg = ("error", "❌ Invalid Name! Letters only.")
    elif name in st.session_state.menu_df['Item'].values:
        st.session_state.status_msg = ("error", "❌ Item already exists!")
    elif price <= 0:
        st.session_state.status_msg = ("error", "❌ Price must be greater than 0.")
    else:
        new_row = pd.DataFrame({'Item': [name], 'Price': [int(price)]})
        st.session_state.menu_df = pd.concat([st.session_state.menu_df, new_row], ignore_index=True)
        st.session_state.status_msg = ("success", f"✅ Added {name}!")
        st.session_state.name_in = ""
        st.session_state.price_in = 0

def add_to_cart_callback():
    selected_item = st.session_state.cart_item_in
    qty = st.session_state.cart_qty_in
    if not selected_item:
        st.session_state.cart_msg = ("warning", "⚠️ Please select an item.")
        return
    unit_price = st.session_state.menu_df.loc[st.session_state.menu_df['Item'] == selected_item, 'Price'].values[0]
    total_price = unit_price * qty
    new_cart_item = pd.DataFrame({'Item': [selected_item], 'Price': [unit_price], 'Qty': [qty], 'Total': [total_price]})
    st.session_state.cart_df = pd.concat([st.session_state.cart_df, new_cart_item], ignore_index=True)
    st.session_state.cart_msg = ("success", f"🛒 Added {qty} x {selected_item}!")
    st.session_state.cart_item_in = None 
    st.session_state.cart_qty_in = 1

def finalize_bill_callback():
    # 1. Save Current Bill to "Last Bill" state before clearing
    st.session_state.last_bill_df = st.session_state.cart_df.copy()
    st.session_state.last_bill_total = st.session_state.cart_df['Total'].sum()
    
    # 2. Clear Cart
    st.session_state.cart_df = st.session_state.cart_df.iloc[0:0]
    st.session_state.cart_msg = ("success", "✅ Bill Finalized!")


# --- 4. UI CONFIGURATION 🖥️ ---
st.set_page_config(page_title="Restaurant POS", page_icon="🍔", layout="wide")
st.title("🍔 Restaurant Management System")

tab1, tab2, tab3 = st.tabs(["📜 Menu Management", "🗑️ Delete Item", "🧾 Create Invoice"])

# --- TAB 1: ADD & VIEW MENU ---
with tab1:
    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader("Add New Item")
        st.text_input("Item Name", key="name_in", placeholder="e.g. Pasta")
        st.number_input("Unit Price", min_value=0, step=10, key="price_in")
        st.button("➕ Add to Menu", on_click=add_menu_item_callback, use_container_width=True)
        if st.session_state.status_msg:
            type_, msg = st.session_state.status_msg
            if type_ == "success": st.success(msg)
            elif type_ == "warning": st.warning(msg)
            elif type_ == "error": st.error(msg)
            st.session_state.status_msg = None
    with col2:
        st.subheader("Current Menu")
        st.dataframe(st.session_state.menu_df, use_container_width=True, hide_index=True)

# --- TAB 2: DELETE ITEM ---
with tab2:
    st.subheader("Remove Item")
    menu_list = st.session_state.menu_df['Item'].tolist()
    if menu_list:
        item_to_delete = st.selectbox("Select Item to Remove", menu_list)
        if st.button("🗑️ Delete Item", type="primary"):
            st.session_state.menu_df = st.session_state.menu_df[st.session_state.menu_df['Item'] != item_to_delete].reset_index(drop=True)
            st.success(f"Removed {item_to_delete}.")
            st.rerun()
    else:
        st.info("Menu is empty.")

# --- TAB 3: INVOICE ---
with tab3:
    st.subheader("Billing Section")
    c1, c2, c3 = st.columns([2, 1, 1])
    
    with c1:
        current_options = st.session_state.menu_df['Item'].tolist()
        st.selectbox("Select Product", options=current_options, placeholder="Choose an item...", key="cart_item_in", index=None)
        
    with c2:
        st.number_input("Quantity", min_value=1, key="cart_qty_in")
        
    with c3:
        # Dynamic Price Preview (No Dollar Sign)
        selected_item = st.session_state.cart_item_in
        qty = st.session_state.cart_qty_in
        
        if selected_item and selected_item in current_options:
            unit_price = st.session_state.menu_df.loc[st.session_state.menu_df['Item'] == selected_item, 'Price'].values[0]
            total_preview = unit_price * qty
            # REMOVED $ SIGN
            st.metric("Total Price", f"{total_preview}", help=f"Unit Price: {unit_price}")
        else:
            st.write("") 
            st.write("")
        st.button("🛒 Add to Cart", on_click=add_to_cart_callback, use_container_width=True)

    if st.session_state.cart_msg:
        type_, msg = st.session_state.cart_msg
        if type_ == "success": st.success(msg)
        elif type_ == "warning": st.warning(msg)
        st.session_state.cart_msg = None

    st.markdown("---")
    
    col_cart, col_total = st.columns([3, 1])
    
    with col_cart:
        st.subheader("Current Cart")
        if not st.session_state.cart_df.empty:
            st.dataframe(st.session_state.cart_df, use_container_width=True, hide_index=True)
        else:
            st.info("Cart is empty.")
            
    with col_total:
        st.subheader("Total")
        if not st.session_state.cart_df.empty:
            grand_total = st.session_state.cart_df['Total'].sum()
            # REMOVED $ SIGN
            st.metric("Total Bill", f"{grand_total}")
            st.button("✅ Finalize Bill", type="primary", use_container_width=True, on_click=finalize_bill_callback)

    # --- BILL COPY SECTION (Appears after Finalizing) ---
    if st.session_state.last_bill_df is not None and not st.session_state.last_bill_df.empty:
        st.markdown("---")
        st.success("🎉 Bill Generated Successfully!")
        
        st.subheader("🧾 Invoice Copy")
        
        # Display the receipt nicely
        col_rec1, col_rec2 = st.columns([2, 1])
        with col_rec1:
            st.dataframe(st.session_state.last_bill_df, use_container_width=True, hide_index=True)
        with col_rec2:
            st.metric("Final Amount Paid", f"{st.session_state.last_bill_total}")
            
            # PDF DOWNLOAD BUTTON
            pdf_data = create_pdf(st.session_state.last_bill_df, st.session_state.last_bill_total)
            st.download_button(
                label="📄 Download PDF Invoice",
                data=pdf_data,
                file_name=f"invoice_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                mime="application/pdf",
                use_container_width=True
            )