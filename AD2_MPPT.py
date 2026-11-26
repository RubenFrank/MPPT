

from pydwf import DwfAnalogOutFunction,DwfAnalogOutNode, DwfLibrary, DwfState, DwfTriggerSource, DwfAcquisitionMode, DwfAnalogOutIdle
import time #from time import *
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import animation
import threading as th
#Eigene Lib
from mppt_lib import * 

MODE="P&O"#"P&O" #MPPT-Modus: "IC"-->Incremental Conductance oder "P&O"-->Perturb & Observe

SHUNT_RES = 20.0
KP = -0.010
KI = -0.01

dwf = DwfLibrary()

with dwf.deviceControl.open(-1) as device:

    analogIn  = device.analogIn
    analogOut = device.analogOut

    out_ch = 0
    node = DwfAnalogOutNode.Carrier

    #Spannungsversorgung OPV anschalten
    device.analogIO.enableSet(True)
    device.analogIO.channelNodeSet(0,0,True)
    device.analogIO.channelNodeSet(0,1,5.0)
    device.analogIO.configure()


    #Funktionsgenerator einstellen (Ramp up)
    analogOut.nodeEnableSet(out_ch, node, True)
    analogOut.nodeFunctionSet(out_ch, node, DwfAnalogOutFunction.RampUp)
    analogOut.idleSet(out_ch, DwfAnalogOutIdle.Initial)
    analogOut.nodeAmplitudeSet(out_ch, node, 0.2)
    analogOut.nodeOffsetSet(out_ch, node, 0.2)
    analogOut.nodeFrequencySet(out_ch, node, 1)

    analogOut.runSet(out_ch, 1)
    analogOut.repeatSet(out_ch, 1)

    #Oszi einstellen
    sample_rate = 8000.0
    duration = 1
    num_samples = int(sample_rate * duration)
    analogIn.channelEnableSet(0, True)
    analogIn.channelRangeSet(0, 8.0)
    analogIn.channelEnableSet(1, True)
    analogIn.channelRangeSet(1, 0.4)
    analogIn.acquisitionModeSet(DwfAcquisitionMode.Single)
    analogIn.frequencySet(sample_rate)
    analogIn.bufferSizeSet(num_samples)
    analogIn.triggerSourceSet(DwfTriggerSource.AnalogOut1)
    analogIn.triggerPositionSet(duration/2)

    #Messung Starten (Ramp up)
    analogIn.configure(False, True)
    time.sleep(0.05)
    analogOut.configure(out_ch, True)

    while analogIn.status(True) != DwfState.Done:
        time.sleep(0.01)

    print("Ramp-Up abgeschlossen.")

    #Werte aus dem Ramp-Up auswerten und MPP bestimmen    
    pv_voltage = analogIn.statusData(0, num_samples)
    pv_current = analogIn.statusData(1, num_samples)/SHUNT_RES
    t = np.linspace(0, duration, num_samples)
    mpp=np.argmax(pv_voltage * pv_current)
    v_oc = float(np.max(pv_voltage))
    
    #Ausgang auf DC stellen
    analogOut.nodeFunctionSet(out_ch, node, DwfAnalogOutFunction.DC)
    analogOut.runSet(out_ch, 0)
    analogOut.repeatSet(out_ch, 0)
    analogOut.nodeOffsetSet(out_ch, node, 0.0)
    analogOut.configure(out_ch, True)

    # Oszi für Live-Punkt in kontinuierlichen Modus umschalten
    analogIn.triggerSourceSet(DwfTriggerSource.None_)
    analogIn.acquisitionModeSet(DwfAcquisitionMode.ScanShift)
    analogIn.configure(False, True)


    mppt=MPPT(v_oc=v_oc, v_step=0.01, kp=KP, ki=KI, out_max=0.4) #MPPT-Objekt erstellen

    data_lock=th.Lock() #Lock für Threading
    shared_data={
        "voltage": 0.0,
        "current": 0.0,
        "v_ref": v_oc,
        "running": True
    }
    log_data ={
        "voltage": [],
        "current": [],
        "v_ref": [],
        "timestamp": [],
        "v_opv": []
    }

    def control_loop():
       
        t=0
        while True:
            with data_lock:
                v_ref=shared_data["v_ref"]
                if not shared_data["running"]:
                    break

            analogIn.status(True)  # Update the status
            voltage = analogIn.statusSample(0)  
            current = analogIn.statusSample(1)/SHUNT_RES

            v_opv= mppt.pi_update(ref=v_ref, measure=voltage)

            analogOut.nodeOffsetSet(out_ch, node, v_opv)

            log_data["timestamp"].append(t)
            log_data["voltage"].append(voltage)
            log_data["current"].append(current)
            log_data["v_ref"].append(v_ref)
            log_data["v_opv"].append(v_opv)
            t+=0.005

            with data_lock:
                shared_data["voltage"] = voltage
                shared_data["current"] = current

            time.sleep(0.005)  # Control loop interval

    control_thread = th.Thread(target=control_loop, daemon=True)
    control_thread.start()

    fig=plt.figure(figsize=(8,6), layout="constrained")
    ax1=fig.add_subplot(1,1,1)
    #ax2=fig.add_subplot(2,1,2)
    
    ax1.plot(pv_voltage, pv_current, "b-", label="PV-Kennlinie")
    ax1.plot(pv_voltage[mpp], pv_current[mpp], marker="x",color="green",markersize="10",mew="2",label="MPP")
    
    [lin1]=ax1.plot([0], [0], "ro", label="aktueller AP")
    
    ax1.grid()
    ax1.legend()
    ax1.set_xlabel("Spannung/V")
    ax1.set_ylabel("Strom/A")
    
    def update(frame):   
        with data_lock:
            voltage=shared_data["voltage"]
            current=shared_data["current"]

        if MODE == "IC":
            v_ref = mppt.IncCon(voltage, current)  # Update the reference voltage using the MPPT IncCon algorithm
        else:
            v_ref = mppt.PaO(voltage, current)  # Update the reference voltage using the MPPT P&O algorithm

        with data_lock:
            shared_data["v_ref"] = v_ref

        lin1.set_xdata([voltage])
        lin1.set_ydata([current])
        return [lin1]

    ani=animation.FuncAnimation(fig=fig, func=update, interval=200, cache_frame_data=False, blit=False)

    plt.show()

    with data_lock:
        shared_data["running"] = False
    control_thread.join()

    analogOut.reset(out_ch)

print("Messung abgeschlossen.")

fig2=plt.figure(figsize=(8,6), layout="constrained")
ax1=fig2.add_subplot(4,1,1)
ax2=fig2.add_subplot(4,1,2, sharex=ax1)
ax3=fig2.add_subplot(4,1,3, sharex=ax1)
ax4=fig2.add_subplot(4,1,4, sharex=ax1)

ax1.plot(log_data["timestamp"], log_data["voltage"], "b-", label="Spannung")
ax1.set_ylabel("Spannung/V")
ax1.set_xlabel("Zeit/s")
ax1.grid()

ax2.plot(log_data["timestamp"], log_data["v_ref"], "g-", label="Soll-Spannung")
ax2.set_ylabel("Referenz/V")
ax2.set_xlabel("Zeit/s")
ax2.grid()

ax3.plot(log_data["timestamp"], log_data["current"], "r-", label="Strom")
ax3.set_ylabel("Strom/A")
ax3.set_xlabel("Zeit/s")
ax3.grid()

ax4.plot(log_data["timestamp"], log_data["v_opv"], "m-", label="Ausgang")
ax4.set_ylabel("Ausgang/V")
ax4.set_xlabel("Zeit/s")
ax4.grid()  

plt.show()
