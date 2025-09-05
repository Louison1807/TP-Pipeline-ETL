import pandas as pd
import sqlite3
import os
from datetime import datetime

# Constantes
DATA_DIR = "data"
RAW_DATA_DIR = os.path.join(DATA_DIR, "raw_data")
CLEANED_DB_PATH = "ecommerce_cleaned.db"

def calculate_daily_stock(date: datetime):
    """Calcule le stock journalier (stock initial - quantités commandées)."""
    products_path = os.path.join(RAW_DATA_DIR, "products", str(date.year), str(date.month), f"{date.day}.csv")
    orders_path = os.path.join(RAW_DATA_DIR, "orders", str(date.year), str(date.month), f"{date.day}.csv")
    
    if not (os.path.exists(products_path) and os.path.exists(orders_path)):
        print(f"Fichiers produits ou commandes manquants pour {date.strftime('%Y-%m-%d')}")
        return None
    
    products_df = pd.read_csv(products_path)
    orders_df = pd.read_csv(orders_path)
    
    orders_agg = orders_df.groupby('product_id')['quantity'].sum().reset_index()
    stock_df = products_df[['product_id', 'stock']].merge(orders_agg, on='product_id', how='left')
    stock_df['quantity'] = stock_df['quantity'].fillna(0)
    stock_df['stock_final'] = (stock_df['stock'] - stock_df['quantity']).clip(lower=0)
    stock_df['date'] = date.strftime('%Y-%m-%d')
    
    print(f"Stock journalier calculé pour {date.strftime('%Y-%m-%d')}: {stock_df.shape[0]} produits")
    return stock_df

def track_new_customers(date: datetime):
    """Identifie les nouveaux clients pour une date donnée."""
    current_path = os.path.join(RAW_DATA_DIR, "clients", str(date.year), str(date.month), f"{date.day}.csv")
    if not os.path.exists(current_path):
        print(f"Fichier clients {current_path} non trouvé.")
        return None
    
    current_df = pd.read_csv(current_path)
    all_previous = []
    for year in range(2024, date.year + 1):
        for month in range(1, 13 if year < date.year else date.month):
            for day in range(1, 32):
                try:
                    path = os.path.join(RAW_DATA_DIR, "clients", str(year), str(month), f"{day}.csv")
                    if os.path.exists(path) and datetime(year, month, day) < date:
                        df = pd.read_csv(path)
                        all_previous.append(df[['customer_id']])
                except:
                    continue
    
    if all_previous:
        previous_df = pd.concat(all_previous).drop_duplicates(subset=['customer_id'])
        new_customers = current_df[~current_df['customer_id'].isin(previous_df['customer_id'])]
    else:
        new_customers = current_df
    
    new_customers = new_customers[['customer_id', 'firstname', 'lastname', 'email']]
    new_customers['date'] = date.strftime('%Y-%m-%d')
    
    print(f"Nouveaux clients pour {date.strftime('%Y-%m-%d')}: {new_customers.shape[0]}")
    return new_customers

def calculate_monthly_revenue(year: int, month: int):
    """Calcule le chiffre d'affaires mensuel en utilisant une table de prix."""
    orders_paths = []
    for day in range(1, 32):
        path = os.path.join(RAW_DATA_DIR, "orders", str(year), str(month), f"{day}.csv")
        if os.path.exists(path):
            orders_paths.append(path)
    
    if not orders_paths:
        print(f"Aucune commande trouvée pour {year}-{month}")
        return None
    
    orders_df = pd.concat([pd.read_csv(p) for p in orders_paths])
    
    conn = sqlite3.connect(CLEANED_DB_PATH)
    try:
        prices_df = pd.read_sql_query("SELECT product_id, price FROM product_prices", conn)
    except:
        print("Table product_prices non trouvée dans la base SQLite")
        return None
    finally:
        conn.close()
    
    revenue_df = orders_df.merge(prices_df[['product_id', 'price']], on='product_id', how='left')
    revenue_df['price'] = revenue_df['price'].fillna(0.0)
    revenue_df['revenue'] = revenue_df['quantity'] * revenue_df['price']
    
    total_revenue = revenue_df['revenue'].sum()
    result = pd.DataFrame({'year': [year], 'month': [month], 'revenue': [total_revenue]})
    
    print(f"Chiffre d'affaires pour {year}-{month}: {total_revenue}")
    return result

def enrich_and_load(date: datetime):
    """Orchestre l'enrichissement et l'enregistrement des résultats analytiques."""
    stock_df = calculate_daily_stock(date)
    new_customers_df = track_new_customers(date)
    
    conn = sqlite3.connect(CLEANED_DB_PATH)
    try:
        if stock_df is not None and not stock_df.empty:
            stock_df.to_sql("daily_stock", conn, if_exists='append', index=False)
            print("Stock journalier enregistré dans la table daily_stock")
        if new_customers_df is not None and not new_customers_df.empty:
            new_customers_df.to_sql("new_customers", conn, if_exists='append', index=False)
            print("Nouveaux clients enregistrés dans la table new_customers")
        
        if date.day == 1:
            prev_month = (date.replace(day=1) - pd.Timedelta(days=1)).replace(day=1)
            revenue_df = calculate_monthly_revenue(prev_month.year, prev_month.month)
            if revenue_df is not None and not revenue_df.empty:
                revenue_df.to_sql("monthly_revenue", conn, if_exists='append', index=False)
                print(f"Chiffre d'affaires pour {prev_month.year}-{prev_month.month} enregistré")
    finally:
        conn.close()

if __name__ == "__main__":
    # 🔹 Ici on fixe directement la date
    test_date = datetime.strptime("2024-05-10", "%Y-%m-%d").date()
    print(f"Enrichissement lancé pour {test_date}")
    enrich_and_load(test_date)
    print("Enrichissement terminé")
