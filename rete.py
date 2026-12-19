import csv
from mininet.net import Mininet
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.node import OVSBridge
from mininet.node import OVSKernelSwitch, RemoteController
from buffer_link import BufferLink
from mininet.net import Containernet

net = Mininet(controller=None)

# 1. Devices (ip=None: no address yet)
r1 = net.addHost('r1', ip=None)
r2 = net.addHost('r2', ip=None)
h1 = net.addHost('h1', ip=None)
h2 = net.addHost('h2', ip=None)
h3 = net.addHost('h3', ip=None)

R1 = net.addRouter("R1", ip=None)
R2 = net.addRouter()
R3 = net.addRouter()
R4 = net.addRouter()

S0 = add.switch()
SA = add.switch()
SB = add.switch()
SC = add.switch()



# FINE
CLI(net)
net.stop()