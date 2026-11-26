import pandas as pd
import numpy as np
from tkinter import messagebox,filedialog
import matplotlib.pyplot as plt

file=filedialog.askopenfilenames(title=f"Dateien auswählen", filetypes=[("CSV-Datei","*.csv"), ("Alle Dateien", "*.*")])

df=pd.read_csv(file[0])

df.iloc[:, 1] = df.iloc[:, 1] / 10

print(df)
print("Change in CSV? [y/n]")
decision = input()
if decision == "y":
    df.to_csv(file[0], index=False)
    print("CSV file has been changed.")    
