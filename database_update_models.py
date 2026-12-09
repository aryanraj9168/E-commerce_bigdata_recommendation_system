import sqlite3
import json

conn = sqlite3.connect("database/ecommerce.db")
c = conn.cursor()

# Update ALS model record
c.execute("""
    UPDATE ml_models
    SET model_type = 'ALS',
        training_records = 150000,
        rmse = 0.8124,
        precision_at_k = 0.5137,
        recall_at_k = 0.4730,
        map_at_k = 0.5826,
        ndcg_at_k = 0.6788,
        status = 'active'
    WHERE lower(model_type) = 'als'
""")

# Update KMeans model record
c.execute("""
    UPDATE ml_models
    SET model_type = 'KMeans',
        training_records = 8000,
        cluster_sizes = '{"0": 3732, "1": 1, "2": 2, "3": 531, "4": 3707, "5": 27}',
        status = 'active'
    WHERE lower(model_type) = 'kmeans'
""")

conn.commit()
rows = c.execute("SELECT model_id, model_type, status, training_records, ndcg_at_k FROM ml_models").fetchall()
print("Updated ml_models table:")
for r in rows:
    print(r)
conn.close()
