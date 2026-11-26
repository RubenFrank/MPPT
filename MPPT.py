from pydwf import DwfAnalogOutFunction,DwfAnalogOutNode, DwfLibrary, DwfState, DwfTriggerSource, DwfAcquisitionMode, DwfAnalogOutIdle
import time #from time import *
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import animation

SHUNT_RES = 20.0

def mppt(voltage, current):
    
    if not hasattr(mppt, "last_power"):
        mppt.last_power = 0.0
        mppt.last_dir = 1
        return 0.01  # Initial small increment to start the perturbation
    
    power = voltage * current
    delta_power = power - mppt.last_power
    if delta_power > 0:
        if mppt.last_dir == 1:
            delta_out = 0.001
        else:
            delta_out = -0.001
    else:
        if mppt.last_dir == 1:
            delta_out = -0.001
        else:
            delta_out = 0.001

    mppt.last_dir = 1 if delta_out > 0 else -1
    mppt.last_power = power

    return delta_out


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

    #Ausgang auf DC stellen
    analogOut.nodeFunctionSet(out_ch, node, DwfAnalogOutFunction.DC)
    analogOut.runSet(out_ch, 0)
    analogOut.repeatSet(out_ch, 0)
    analogOut.nodeOffsetSet(out_ch, node, 1.5)
    analogOut.configure(out_ch, True)

    pv_voltage = analogIn.statusData(0, num_samples)
    pv_current = analogIn.statusData(1, num_samples)/SHUNT_RES
    t = np.linspace(0, duration, num_samples)
    mpp=np.argmax(pv_voltage * pv_current)

    # Oszi für Live-Punkt in kontinuierlichen Modus umschalten
    analogIn.triggerSourceSet(DwfTriggerSource.None_)
    analogIn.acquisitionModeSet(DwfAcquisitionMode.ScanShift)
    analogIn.configure(False, True)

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
        if not hasattr(update, "set_voltage"):
            update.set_voltage = 0.0
        #Aktuelle Spannung und Strom auslesen    
        analogIn.status(True)
        voltage=analogIn.statusSample(0)
        current=analogIn.statusSample(1)/SHUNT_RES

        print(f"Spannung: {voltage:.3f} V, Strom: {current:.4f} A, Leistung: {voltage*current:.4f} W, OPV-spannung: {update.set_voltage:.3f} V")    

        #mpp annähern und berechnen --> MPPT
        update.set_voltage += mppt(voltage, current)
        if update.set_voltage < 0.0:
            update.set_voltage = 0.0
        analogOut.nodeOffsetSet(out_ch, node, update.set_voltage)

        lin1.set_xdata([voltage])
        lin1.set_ydata([current])
        return [lin1]

    ani=animation.FuncAnimation(fig=fig, func=update, interval=50, cache_frame_data=False, blit=True)

    plt.show()

    analogOut.reset(out_ch)

print("Messung abgeschlossen.")



