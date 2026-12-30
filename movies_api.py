import json
from configparser import ConfigParser
from pathlib import Path

import pandas as pd
import requests

secret_path = Path(__file__).with_name("secrets.toml")
secret = ConfigParser(interpolation=None)
secret.read(secret_path, encoding="utf-8")
try:
    API_key = secret["tmdb"]["api_key"].strip().strip("\"'")
except (KeyError, TypeError):
    API_key = ""
if not API_key:
    raise RuntimeError(
        "Add [tmdb] api_key to secrets.toml before running the TMDB backfill"
    )


def source_key(frame):
    return (
        frame["Date"].astype(str).str.strip()
        + "|"
        + frame["Name"].fillna("").astype(str).str.strip().str.casefold()
    )

#Read in data
df = pd.read_csv(r'watched.csv')
try:
    existing = pd.read_csv(r'lb_tmdb.csv')
except FileNotFoundError:
    existing = pd.DataFrame()

if existing.empty:
    df_new = df.copy()
else:
    existing_keys = set(source_key(existing))
    df_new = df.loc[~source_key(df).isin(existing_keys)].copy()
df = df_new


#Drop Letterboxd URI
df.drop(['Letterboxd URI'], axis=1, inplace=True)
#Initialize columns for desired info
df['id'] = 000000
df['original_language'] = 'en'
df['overview'] = 'blank'
df['popularity'] = 0.00
df['vote_average'] = 0.00
df['vote_count'] = 0.00
df['genres'] = 'blank'
df['revenue'] = 000000
df['runtime'] = 000
df['tagline'] = 'blank'


#Initial for loop to pull high-level info about the film
for i in range (0,len(df)):
    title=format(df.iloc[i,1])
    query = 'https://api.themoviedb.org/3/search/movie?api_key='+API_key+'&query='+title+''
    response =  requests.get(query)
    if response.status_code==200:
        json_format = json.loads(response.text)
        if len(json_format['results']) > 0 :
            df.iloc[i,3] = str(json_format['results'][0]['id'])
            df.iloc[i,4] = str(json_format['results'][0]['original_language'])
            df.iloc[i,5] = str(json_format['results'][0]['overview'])
            df.iloc[i,6] = str(json_format['results'][0]['popularity'])
            df.iloc[i,7] = str(json_format['results'][0]['vote_average'])
            df.iloc[i,8] = str(json_format['results'][0]['vote_count'])
        else:
            i = i + 1
    else:
        i = i + 1

#Secondary Pull that uses Movie ID to get more info
for i in range (0,len(df)):
    title=format(df.iloc[i,3])
    query = 'https://api.themoviedb.org/3/movie/'+title+'?api_key='+API_key+''
    if df.iloc[i,3] != '000000':
       response =  requests.get(query)
       if response.status_code==200:
            json_format = json.loads(response.text)
            df.iloc[i,9] = str(json_format['genres'])
            df.iloc[i,10] = str(json_format['revenue'])
            df.iloc[i,11] = str(json_format['runtime'])
            df.iloc[i,12] = str(json_format['tagline'])
       else:
           i = i + 1
    else:
        i = i + 1

if df.empty:
    print("No missing watched entries")
else:
    print(df)
    df.to_csv(r'lb_tmdb_newentries.csv',header=True, index = False)

api_results = pd.concat([existing,df],ignore_index=True)
api_results = api_results.drop_duplicates(subset=['Date','Name'],keep='last')
api_results.sort_values(by='Date',inplace=True)
api_results.to_csv(r'lb_tmdb.csv',header=True, index = False)

