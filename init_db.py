from models import Base
from database import engine

Base.metadata.create_all(engine)
print("数据库表创建完成")
