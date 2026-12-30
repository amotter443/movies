#Load Requisite Libraries
from configparser import ConfigParser
from pathlib import Path
from urllib.parse import quote_plus
import pandas as pd
from pymongo import MongoClient


#Load Data
df_new = pd.read_csv(r'movie_data_final.csv')
cast_new = pd.read_csv(r'cast_stats.csv')
crew_new = pd.read_csv(r'crew_stats.csv')
cast_trended_new = pd.read_csv(r'cast_trended_stats.csv')
crew_trended_new = pd.read_csv(r'crew_trended_stats.csv')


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

######### Final Dataframe section #########

collection = db.get_collection("master_df")

# Replace the complete master dataset so reruns are idempotent and do not
# depend on a hard-coded last-run date.
collection.delete_many({})
collection.insert_many(df_new.to_dict('records'))

######### Cast Dataframe section #########

#Connect to cast, wipe df, write new records
collection = db.get_collection("cast")
collection.delete_many(({}))
collection.insert_many(cast_new.to_dict('records'))

#Connect to cast_trended, wipe df, write new records
collection = db.get_collection("cast_trended")
collection.delete_many(({}))
collection.insert_many(cast_trended_new.to_dict('records'))


######### Crew Dataframe section #########

#Connect to crew, wipe df, write new records
collection = db.get_collection("crew")
collection.delete_many(({}))
collection.insert_many(crew_new.to_dict('records'))

#Connect to crew_trended, wipe df, write new records
collection = db.get_collection("crew_trended")
collection.delete_many(({}))
collection.insert_many(crew_trended_new.to_dict('records'))