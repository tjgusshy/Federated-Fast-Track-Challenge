# %%
import pandas as pd
import requests

# %%
response = requests.get(url, params=params)
data = response.json()

# %%
df = pd.DataFrame(data["hourly"])
df.head()