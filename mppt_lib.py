

class MPPT:
    def __init__(self, v_oc, v_step=0.001, kp=0.0, ki=0.0, out_max=0.0):
        #PV-Module
        self.v_ref = v_oc
        self.v_oc = v_oc
        self.v_step = v_step
        #Perturb & Observe
        self.last_power = 0.0
        self.v_delta= -v_step  # Start with a negative perturbation
        #Incremental Conductance
        self.last_current = 0.0
        self.last_voltage = v_oc
        #für PI-Regler:
        self.kp = kp
        self.ki = ki
        self.integral = 0.0
        self.out_max= out_max
        
        self.v_opv = 0.0

    def PaO(self, voltage, current):

        power = voltage * current
        delta_power = power - self.last_power

        if delta_power < 0:
            if self.v_delta < 0:
                self.v_delta = self.v_step
            else:
                self.v_delta = -self.v_step
    
        self.last_power = power

        self.v_ref += self.v_delta

        if self.v_ref > self.v_oc:
            self.v_ref = self.v_oc
        elif self.v_ref < 0:
            self.v_ref = 0  
        
        return self.v_ref
    
    def IncCon(self, voltage, current):
        power = voltage * current
        delta_power = power - self.last_power
        delta_voltage = voltage - self.last_voltage
        delta_current = current - self.last_current

        if abs(delta_voltage) < 1e-3:
            if abs(delta_current) < 1e-3:
                self.v_delta = 0.0
            elif delta_current > 0:
                self.v_delta = self.v_step
            else:
                self.v_delta = -self.v_step

        else:
            dpv=delta_power / delta_voltage
            if abs(dpv) < 1e-3:
                self.v_delta = 0.0
            elif dpv > 0:
                self.v_delta = self.v_step
            else:
                self.v_delta = -self.v_step

        self.last_power = power
        self.last_voltage = voltage
        self.last_current = current

        self.v_ref += self.v_delta

        if self.v_ref > self.v_oc:
            self.v_ref = self.v_oc
        elif self.v_ref < 0:
            self.v_ref = 0

        return self.v_ref

    def pi_set(self, kp, ki, out_max):
        self.kp = kp
        self.ki = ki
        self.out_max = out_max

    def pi_update(self, ref, measure):
        
        error = ref - measure
        
        p_term = self.kp * error

        self.integral += error #beim integral wird dt wegen vereinfachung weggelassen, in ki einberechnen!
        i_term= self.ki * self.integral 

        self.v_opv = p_term + i_term
        if self.v_opv > self.out_max:
            self.v_opv = self.out_max
            self.integral -= error  # Prevent integral windup
        elif self.v_opv < 0:
            self.v_opv = 0
            self.integral -= error  # Prevent integral windup
        
        return self.v_opv


    
    