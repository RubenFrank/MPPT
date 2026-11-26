import pandas as pd
from tkinter import filedialog 


file=filedialog.askopenfilename(title=f"Datei auswählen", filetypes=[("CSV-Datei","*.csv"), ("Alle Dateien", "*.*")])

df=pd.read_csv(file)

print(f"Es gibt {df.shape[0]} Zeilen und {df.shape[1]} Spalten in der Datei {file}.\nWie viele Zeilen sollen Behalten werden?")
keep=int(input())
print(f"Es werden die ersten {keep} Zeilen behalten und die restlichen {df.shape[0]-keep} Zeilen gelöscht. [y=yes]")
decision=input()
if decision == "y":
    df=df.iloc[:keep]
    df.to_csv(file, index=False)
    print(f"Die Datei wurde erfolgreich bearbeitet und gespeichert.")