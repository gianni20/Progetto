import csv
from mininet.net import Mininet
from mininet.node import RemoteController, OVSKernelSwitch, OVSBridge
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.topo import Topo
from buffer_link import BufferLink
import csv
import glob
import os

PERCORSO_PY = '/home/gianni/.conda/envs/cn/bin/python'


class MyTopology(Topo):
    def __init__(self):
        Topo.__init__(self)

        # 1. COLLECTOR
        collector = self.addHost('collector', ip='10.0.0.10/24')

        # 2. Switch L2
        s0 = self.addSwitch('s0', cls=OVSBridge, dpid='0000000000000010')
        sa = self.addSwitch('sa', cls=OVSBridge, dpid='0000000000000011')
        sb = self.addSwitch('sb', cls=OVSBridge, dpid='0000000000000012')
        sc = self.addSwitch('sc', cls=OVSBridge, dpid='0000000000000013')

        # 3. Router SDN
        r1 = self.addSwitch('r1', dpid='0000000000000001')
        r2 = self.addSwitch('r2', dpid='0000000000000002')
        r3 = self.addSwitch('r3', dpid='0000000000000003')
        r4 = self.addSwitch('r4', dpid='0000000000000004')

        self.addLink(r1, r2, cls=BufferLink, bw=100, delay='2ms')
        self.addLink(r1, r3, cls=BufferLink, bw=100, delay='5ms')
        self.addLink(r3, r4, cls=BufferLink, bw=1, delay='50ms') # link radio

        # 5. Link Router -> Switch L2 e COLLECTOR
        self.addLink(collector, s0, cls=BufferLink, bw=100, delay='1ms')
        self.addLink(s0, r1, cls=BufferLink, bw=100, delay='1ms')
        self.addLink(r2, sa, cls=BufferLink, bw=100, delay='1ms')
        self.addLink(r3, sb, cls=BufferLink, bw=100, delay='1ms')
        self.addLink(r4, sc, cls=BufferLink, bw=100, delay='1ms')

        # 6. Sensori letti da nodi.csv
        mappa_switch = {'A': sa, 'B': sb, 'C': sc}
        with open('nodi.csv', mode='r', encoding='utf-8') as f:
            for riga in csv.DictReader(f):
                node_id = riga['node_id'].strip()
                edificio = riga['edificio'].strip().upper()
                ip = riga['ip'].strip()
                h = self.addHost(node_id, ip=ip)
                self.addLink(h, mappa_switch[edificio], cls=BufferLink, bw=100, delay='1ms')


def topology():
    net = Mininet(controller=RemoteController, switch=OVSKernelSwitch, autoSetMacs=True, topo=MyTopology())

    c0 = RemoteController('c0', ip='127.0.0.1', port=6653, protocols="OpenFlow13")
    c0.start()

    info('*** Starting network\n')
    net.start()

    # Default route per COLLECTOR e per tutti i sensori
    net.get('collector').cmd('ip route add default via 10.0.0.1')
    mappa_gw = {'A': '192.168.10.1', 'B': '192.168.20.1', 'C': '192.168.30.1'}
    with open('nodi.csv', mode='r', encoding='utf-8') as f:
        for riga in csv.DictReader(f):
            node_id = riga['node_id'].strip()
            edificio = riga['edificio'].strip().upper()
            net.get(node_id).cmd(f'ip route add default via {mappa_gw[edificio]}')

    # Imposta OpenFlow 1.3 solo sui router r1..r4
    for r in ['r1', 'r2', 'r3', 'r4']:
        net.get(r).cmd(f'ovs-vsctl set Bridge {r} protocols=OpenFlow13')

    # --- Configurazione REST ---
    # Indirizzi IP dei router
    info(c0.cmd('curl -X POST -d \'{"address":"10.0.0.1/24"}\' http://localhost:8080/router/0000000000000001'))
    info(c0.cmd('curl -X POST -d \'{"address":"200.0.0.1/30"}\' http://localhost:8080/router/0000000000000001'))
    info(c0.cmd('curl -X POST -d \'{"address":"200.0.0.5/30"}\' http://localhost:8080/router/0000000000000001'))

    info(c0.cmd('curl -X POST -d \'{"address":"192.168.10.1/24"}\' http://localhost:8080/router/0000000000000002'))
    info(c0.cmd('curl -X POST -d \'{"address":"200.0.0.2/30"}\' http://localhost:8080/router/0000000000000002'))

    info(c0.cmd('curl -X POST -d \'{"address":"192.168.20.1/24"}\' http://localhost:8080/router/0000000000000003'))
    info(c0.cmd('curl -X POST -d \'{"address":"200.0.0.6/30"}\' http://localhost:8080/router/0000000000000003'))
    info(c0.cmd('curl -X POST -d \'{"address":"200.0.0.9/30"}\' http://localhost:8080/router/0000000000000003'))

    info(c0.cmd('curl -X POST -d \'{"address":"192.168.30.1/24"}\' http://localhost:8080/router/0000000000000004'))
    info(c0.cmd('curl -X POST -d \'{"address":"200.0.0.10/30"}\' http://localhost:8080/router/0000000000000004'))

    # Rotte statiche e di default
    info(c0.cmd('curl -X POST -d \'{"destination":"192.168.10.0/24", "gateway":"200.0.0.2"}\' http://localhost:8080/router/0000000000000001'))
    info(c0.cmd('curl -X POST -d \'{"destination":"192.168.20.0/24", "gateway":"200.0.0.6"}\' http://localhost:8080/router/0000000000000001'))
    info(c0.cmd('curl -X POST -d \'{"destination":"192.168.30.0/24", "gateway":"200.0.0.6"}\' http://localhost:8080/router/0000000000000001'))
    info(c0.cmd('curl -X POST -d \'{"destination":"200.0.0.8/30", "gateway":"200.0.0.6"}\' http://localhost:8080/router/0000000000000001'))

    info(c0.cmd('curl -X POST -d \'{"gateway":"200.0.0.1"}\' http://localhost:8080/router/0000000000000002'))

    info(c0.cmd('curl -X POST -d \'{"destination":"192.168.30.0/24", "gateway":"200.0.0.10"}\' http://localhost:8080/router/0000000000000003'))
    info(c0.cmd('curl -X POST -d \'{"gateway":"200.0.0.5"}\' http://localhost:8080/router/0000000000000003'))

    info(c0.cmd('curl -X POST -d \'{"gateway":"200.0.0.9"}\' http://localhost:8080/router/0000000000000004'))
    
    # collector start
    info(net.get('collector').cmd(PERCORSO_PY + ' collector.py > collector.log 2>&1 &'))
    info('*** Running CLI\n')
    CLI(net)

    info('*** Stopping network\n')
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    topology()