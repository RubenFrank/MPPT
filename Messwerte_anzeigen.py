import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import messagebox,filedialog

root=tk.Tk()

root.withdraw()


y_axis=[]
x_axis=[]
p=[]
pmax_idx=[]

#anz_messreihen = int(input())

file=filedialog.askopenfilenames(title=f"Dateien auswählen", filetypes=[("CSV-Datei","*.csv"), ("Alle Dateien", "*.*")])
mmpt_text=""

for n in range(len(file)):
#for n in range(anz_messreihen):
    #file=filedialog.askopenfilename(title=f"Datei {n+1} auswählen", filetypes=[("CSV-Datei","*.csv"), ("Alle Dateien", "*.*")])
    df=pd.read_csv(file[n])
    x_axis.append(df.iloc[:,0].to_numpy())
    y_axis.append(df.iloc[:,1].to_numpy())
    p.append(x_axis[n] *y_axis[n]) 
    pmax_idx.append(np.argmax(p[n]))
    mmpt_text+=f"MPPT{n+1}:      U={x_axis[n][pmax_idx[n]]:.2f} V | I={y_axis[n][pmax_idx[n]]:.4f} A | P={p[n][pmax_idx[n]]:.4f} W\n"



fig=plt.figure(figsize=(8,6), layout="constrained")
fig.suptitle("Messwerte PV-Modul", fontsize=20)
cur=fig.add_subplot(3,1,1)
powe=fig.add_subplot(3,1,2)
text_space=fig.add_subplot(3,1,3)

for n in range(len(file)):
#for n in range(anz_messreihen):
    if n == 0:
        mppt="MPPT"
    else:
        mppt="_nolegend_"
    cur.plot(x_axis[n][pmax_idx[n]],y_axis[n][pmax_idx[n]],label=mppt,marker="x",color="red",markersize="10", mew="5")
    cur.plot(x_axis[n],y_axis[n], label=f"Messung {n+1}",marker=".",markersize="5" )
    powe.plot(x_axis[n][pmax_idx[n]],p[n][pmax_idx[n]],label=mppt,marker="x",color="red",markersize="10",mew="5")
    powe.plot(x_axis[n],p[n], label=f"Messung {n+1}", linestyle="--",marker=".",markersize="5")

cur.set_title("U-I Kennlinie",size=15)    
cur.set(
    xlabel = "Spannung [V]",
    ylabel = "Strom [A]",
    xlim = (0, 7),
    ylim = (0, 0.02))

powe.set_title("U-P Kennlinie",size=15)
powe.set(
    xlabel = "Spannung [V]",
    ylabel = "Leistung [W]",
    xlim = (0, 7))

#cur.legend()
#powe.legend()

cur.grid()
powe.grid()

handles, labels = cur.get_legend_handles_labels()

text_space.axis("off")
text_space.legend(handles, labels, loc="center left", bbox_to_anchor=(0.05, 0.75), fontsize=12)
text_space.text(0.95, 0.75, mmpt_text, ha="right", va="center", fontsize=12)

plt.show()



    