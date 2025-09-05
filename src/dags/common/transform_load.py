import pandas as pd
import sqlite3
import os
from datetime import datetime

# Constantes
DATA_DIR = "data"
RAW_DATA_DIR = os.path.join(DATA_DIR, "raw_data")
CLEANED_DB_PATH = "ecommerce_cleaned.db"

def clean_clients(date: datetime):
    """Nettoie les données clients pour une date donnée."""
    local_path = os.path.join(RAW_DATA_DIR, "clients", str(date.year), str(date.month), f"{date.day}.csv")
    if not os.path.exists(local_path):
        print(f"Fichier clients {local_path} non trouvé.")
        return None
    
    # Charger le fichier CSV
    df = pd.read_csv(local_path)
    
    # Nettoyage
    # 1. Supprimer les doublons sur customer_id
    df = df.drop_duplicates(subset=['customer_id'], keep='first')
    
    # 2. Gérer les valeurs manquantes
    df['firstname'] = df['firstname'].fillna('Unknown')
    df['lastname'] = df['lastname'].fillna('Unknown')
    df['email'] = df['email'].fillna('no_email@example.com')
    
    # 3. Standardiser les formats
    df['email'] = df['email'].str.lower().str.strip()
    df['firstname'] = df['firstname'].str.title().str.strip()
    df['lastname'] = df['lastname'].str.title().str.strip()
    
    # 4. Vérifier les emails valides (simplifié)
    df = df[df['email'].str.contains(r'^[\w\.-]+@[\w\.-]+\.\w+$', regex=True, na=False)]
    
    print(f"Données clients nettoyées pour {date.strftime('%Y-%m-%d')}: {df.shape[0]} lignes")
    return df

def clean_products(date: datetime):
    """Nettoie les données produits pour une date donnée."""
    local_path = os.path.join(RAW_DATA_DIR, "products", str(date.year), str(date.month), f"{date.day}.csv")
    if not os.path.exists(local_path):
        print(f"Fichier produits {local_path} non trouvé.")
        return None
    
    df = pd.read_csv(local_path)
    
    # Nettoyage
    # 1. Supprimer les doublons sur product_id
    df = df.drop_duplicates(subset=['product_id'], keep='first')
    
    # 2. Gérer les valeurs manquantes
    df['product_name'] = df['product_name'].fillna('Unknown')
    df['stock'] = df['stock'].fillna(0)
    
    # 3. Vérifier les valeurs numériques
    df = df[df['stock'] >= 0]
    
    print(f"Données produits nettoyées pour {date.strftime('%Y-%m-%d')}: {df.shape[0]} lignes")
    return df

def clean_orders(date: datetime):
    """Nettoie les données commandes pour une date donnée."""
    local_path = os.path.join(RAW_DATA_DIR, "orders", str(date.year), str(date.month), f"{date.day}.csv")
    if not os.path.exists(local_path):
        print(f"Fichier commandes {local_path} non trouvé.")
        return None
    
    df = pd.read_csv(local_path)
    
    # Nettoyage
    # 1. Supprimer les doublons sur order_id
    df = df.drop_duplicates(subset=['order_id'], keep='first')
    
    # 2. Gérer les valeurs manquantes
    df['customer_id'] = df['customer_id'].fillna('Unknown')
    df['product_id'] = df['product_id'].fillna('Unknown')
    df['quantity'] = df['quantity'].fillna(0)
    
    # 3. Vérifier les quantités
    df = df[df['quantity'] >= 0]
    
    print(f"Données commandes nettoyées pour {date.strftime('%Y-%m-%d')}: {df.shape[0]} lignes")
    return df

def save_to_db(df, table_name: str):
    """Enregistre un DataFrame dans une table SQLite."""
    if df is None or df.empty:
        print(f"Aucune donnée à enregistrer dans {table_name}")
        return
    
    conn = sqlite3.connect(CLEANED_DB_PATH)
    try:
        df.to_sql(table_name, conn, if_exists='append', index=False)
        print(f"Données enregistrées dans la table {table_name}")
    finally:
        conn.close()

def clean_and_load(date: datetime):
    """Orchestre le nettoyage et l'enregistrement des données."""
    # Nettoyage
    clients_df = clean_clients(date)
    products_df = clean_products(date)
    orders_df = clean_orders(date)
    
    # Enregistrement
    save_to_db(clients_df, "cleaned_clients")
    save_to_db(products_df, "cleaned_products")
    save_to_db(orders_df, "cleaned_orders")

if __name__ == "__main__":
    # Tester pour une date spécifique
    test_date = datetime.strptime("2024-05-10", "%Y-%m-%d")
    clean_and_load(test_date)