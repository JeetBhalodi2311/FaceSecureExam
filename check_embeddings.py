"""Diagnostic script to check stored face embeddings in the database."""
import sqlite3
import numpy as np
import io

DB_NAME = "exam_system.db"

def convert_array(text):
    out = io.BytesIO(text)
    out.seek(0)
    return np.load(out)

sqlite3.register_converter("ARRAY", convert_array)

conn = sqlite3.connect(DB_NAME, detect_types=sqlite3.PARSE_DECLTYPES)
c = conn.cursor()
c.execute("SELECT id, username, full_name, face_embedding, role FROM users")
users = c.fetchall()
conn.close()

print(f"Total users in DB: {len(users)}")
print("=" * 70)

for user in users:
    uid, username, full_name, embedding, role = user
    print(f"\nUser ID: {uid}")
    print(f"  Username: {username}")
    print(f"  Full Name: {full_name}")
    print(f"  Role: {role}")
    
    if embedding is None:
        print(f"  Embedding: ** NULL / MISSING **")
    elif isinstance(embedding, np.ndarray):
        norm = np.linalg.norm(embedding)
        print(f"  Embedding shape: {embedding.shape}")
        print(f"  Embedding norm (L2): {norm:.6f}")
        print(f"  Is zero vector: {norm < 1e-6}")
        print(f"  First 5 values: {embedding[:5]}")
    else:
        print(f"  Embedding type: {type(embedding)} (UNEXPECTED!)")

# Compare all pairs
if len(users) >= 2:
    print("\n" + "=" * 70)
    print("\nCROSS-USER EMBEDDING COMPARISON:")
    
    valid_users = [(u[0], u[1], u[3]) for u in users if u[3] is not None and isinstance(u[3], np.ndarray) and np.linalg.norm(u[3]) > 1e-6]
    
    for i in range(len(valid_users)):
        for j in range(i+1, len(valid_users)):
            uid1, name1, emb1 = valid_users[i]
            uid2, name2, emb2 = valid_users[j]
            emb1_n = emb1 / np.linalg.norm(emb1)
            emb2_n = emb2 / np.linalg.norm(emb2)
            dist = np.linalg.norm(emb1_n - emb2_n)
            cosine = np.dot(emb1_n, emb2_n)
            print(f"  {name1} vs {name2}: dist={dist:.4f}, cosine={cosine:.4f} -> {'SAME' if dist < 0.45 else 'DIFFERENT'}")
