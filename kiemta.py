
from db.database import query_df, db_file

print("DATABASE:", db_file())

tables = query_df(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
)

print("DANH SACH BANG:")
print(tables)
