from configparser import ConfigParser
from pathlib import Path
import json

import requests
import numpy as np
import pandas as pd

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

#Read in previous data
df = pd.read_csv(r'lb_tmdb.csv')
cast_full = pd.read_csv(r'cast.csv')
crew_full = pd.read_csv(r'crew.csv')

#Letterboxd logged titles, i.e. titles for the API to search for
title = df['id'].astype(str).tolist()
# Fetch IDs missing from either credits dataset. This repairs partial prior
# runs as well as records omitted by a hard-coded date filter.
cast_ids = set(cast_full['id'].astype(str))
crew_ids = set(crew_full['id'].astype(str))
title = np.array(sorted(set(title) - (cast_ids & crew_ids)))
print(title)

#Iterative approach to pulling all the credits
for i in range (0,len(title)):
        query = 'https://api.themoviedb.org/3/movie/'+title[i]+'/credits?api_key='+API_key+''
        response =  requests.get(query)
        if response.status_code==200:
                json_format = json.loads(response.text)
                if len(json_format['cast']) > 0 or len(json_format['crew']) > 0:
                        #Convert cast dictionary into its own dataframe
                        if len(json_format['cast']) > 0:
                                cast = pd.DataFrame.from_dict(json_format['cast'])
                                cast['id'] = json_format['id']
                                #Remove exteraneous columns
                                cast.drop(['adult','known_for_department','cast_id','character','credit_id','original_name'],axis=1,inplace=True)
                                #Recode Gender to String
                                cast['gender'] = np.where(cast['gender']==1,"Female","Male")

                                #Filter people to only the first 20 credited cast members
                                cast = cast[cast['order']<=20]
                                #If profile image isn't blank add in necessary prefix, else revert to default
                                cast['profile_path'] = np.where(cast['profile_path'].notna(),r'https://image.tmdb.org/t/p/original' + cast['profile_path'].astype(str),r'https://i0.wp.com/s.ltrbxd.com/static/img/avatar1000.a71b6e9c.png?ssl=1')

                        #Convert crew dictionary into its own dataframe
                        if len(json_format['crew']) > 0:
                                crew = pd.DataFrame.from_dict(json_format['crew'])
                                crew['id'] = json_format['id']
                                #Drop exteraneous columns
                                crew.drop(['adult','known_for_department','credit_id','original_name'],axis=1,inplace=True)
                                #Recode Gender to String
                                crew['gender'] = np.where(crew['gender']==1,"Female","Male")
                                #If profile image isn't blank add in necessary prefix, else revert to default
                                crew['profile_path'] = np.where(crew['profile_path'].notna(),r'https://image.tmdb.org/t/p/original' + crew['profile_path'].astype(str),r'https://i0.wp.com/s.ltrbxd.com/static/img/avatar1000.a71b6e9c.png?ssl=1')

                                #Limit departaments to only the ones I'm interested in
                                crew = crew[crew.department.isin(["Writing","Directing","Costume & Make-Up","Editing","Camera"])]
                                #Limit roles to only the ones I'm looking at tracking
                                crew = crew[crew.job.isin(["Director of Photography","Director","Costume Design","Editor","Book","Novel","Screenplay","Writer","Lyricist","Script Consultant"])]

                        #Append to existing df
                        if len(json_format['cast']) > 0:
                                cast_full = pd.concat([cast_full,cast],ignore_index=True)
                        if len(json_format['crew']) > 0:
                                crew_full = pd.concat([crew_full,crew],ignore_index=True)
                        #Print iterator to make sure it doesn't get stuck
                        print(i)
                else:
                        i = i + 1
                        print("Missing cast or crew")
        else:
                i = i + 1
                print("Non-200 response")

#Write to CSV
cast_full = cast_full.drop_duplicates(subset=['id','name','order'],keep='last')
crew_full = crew_full.drop_duplicates(subset=['id','name','job'],keep='last')
cast_full.to_csv(r'cast.csv',header=True, index = False)
crew_full.to_csv(r'crew.csv',header=True, index = False)