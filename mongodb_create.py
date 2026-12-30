#Load Requisite Libraries
from configparser import ConfigParser
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from pymongo import MongoClient


#Load Data
df = pd.read_csv(r'\movie_data_final.csv')
cast = pd.read_csv(r'\cast_stats.csv')
crew = pd.read_csv(r'\crew_stats.csv')
cast_trended = pd.read_csv(r'\cast_trended_stats.csv')
crew_trended = pd.read_csv(r'\crew_trended_stats.csv')


# MongoDB configuration
secret_path = Path(__file__).with_name("secrets.toml")
secret = ConfigParser(interpolation=None)
try:
    with secret_path.open(encoding="utf-8") as secret_file:
        secret.read_file(secret_file)
except FileNotFoundError as exc:
    raise FileNotFoundError(
        f"MongoDB configuration not found: {secret_path}. "
        "Copy secrets.toml.example to secrets.toml and add the Atlas credentials."
    ) from exc


def config_value(name):
    value = secret["mongodb"][name].strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value


username = config_value("username")
password = config_value("password")
cluster_host = config_value("cluster_host").rstrip("/")

# Establish connection to MongoDB
mongo_uri = (
    f"mongodb+srv://{quote_plus(username)}:{quote_plus(password)}"
    f"@{cluster_host}/letterboxd"
    f"?authSource=admin&retryWrites=true&w=majority"
)
conn = MongoClient(mongo_uri)
#Connect to database in cluster
db = conn["letterboxd"]

#Write movie_data_final to master_df collection
collection = db.get_collection("master_df")
collection.insert_many(df.to_dict('records'))

#Write cast to cast collection
collection = db.get_collection("cast")
collection.insert_many(cast.to_dict('records'))

#Write crew to crew collection
collection = db.get_collection("crew")
collection.insert_many(crew.to_dict('records'))

#Write cast_trended to cast_trended collection
collection = db.get_collection("cast_trended")
collection.insert_many(cast_trended.to_dict('records'))

#Write crew_trended to crew_trended collection
collection = db.get_collection("crew_trended")
collection.insert_many(crew_trended.to_dict('records'))