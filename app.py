import os
import sqlite3
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel
import streamlit as st

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
DB_NAME = "invoices.db"


def init_db():
  conn = sqlite3.connect(DB_NAME)
  c = conn.cursor()
  c.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT,
            vendor_name TEXT,
            total_amount REAL,
            due_date TEXT
        )
    """)
  conn.commit()
  conn.close()


def save_invoice(data):
  conn = sqlite3.connect(DB_NAME)
  c = conn.cursor()
  c.execute(
      """
        INSERT INTO invoices (invoice_number, vendor_name, total_amount, due_date)
        VALUES (?, ?, ?, ?)
    """,
      (data.invoice_number, data.vendor_name, data.total_amount, data.due_date),
  )
  conn.commit()
  conn.close()


def get_all_invoices():
  conn = sqlite3.connect(DB_NAME)
  c = conn.cursor()
  c.execute(
      "SELECT id, invoice_number, vendor_name, total_amount, due_date FROM"
      " invoices ORDER BY id DESC"
  )
  rows = c.fetchall()
  conn.close()
  return rows


class InvoiceData(BaseModel):
  invoice_number: str
  vendor_name: str
  total_amount: float
  due_date: str


def extract_invoice(invoice_text: str):
  try:
    completion = client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert invoice extraction assistant. Extract"
                    " the requested fields accurately."
                ),
            },
            {
                "role": "user",
                "content": f"Extract details from this invoice:\n\n{invoice_text}",
            },
        ],
        response_format=InvoiceData,
    )
    return completion.choices[0].message.parsed
  except Exception as e:
    st.error(f"Error vachindi bro: {e}")
    return None


init_db()
st.set_page_config(page_title="AI Invoice Extractor", page_icon="🧾")
st.title("🧾 AI Invoice Extractor")
st.write(
    "Paste unstructured invoice text below to extract structured data and save"
    " it to SQLite."
)

sample_invoice = (
    "Invoice #INV-2026-001 from TechCorp Solutions. Total Amount: $250.00. Due"
    " Date: 2026-11-15."
)
invoice_input = st.text_area("Invoice Text", value=sample_invoice, height=150)

if st.button("Extract & Save", type="primary"):
  if not invoice_input.strip():
    st.warning("Please paste some invoice text first.")
  else:
    with st.spinner("Extracting invoice data..."):
      result = extract_invoice(invoice_input)
      if result:
        save_invoice(result)
        st.success("Extracted and saved to `invoices.db`!")
        st.json(result.model_dump())

st.divider()
st.subheader("Saved Invoices (`invoices.db`)")
rows = get_all_invoices()
if rows:
  st.dataframe(
      rows,
      column_config={
          0: "ID",
          1: "Invoice #",
          2: "Vendor",
          3: st.column_config.NumberColumn("Total ($)", format="$%.2f"),
          4: "Due Date",
      },
      use_container_width=True,
      hide_index=True,
  )
else:
  st.info("No invoices saved yet.")
