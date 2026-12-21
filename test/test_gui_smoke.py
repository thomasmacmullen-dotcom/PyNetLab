"""Optional offscreen GUI smoke test; requires PySide6 to be installed."""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from pynetlab.main_window import MainWindow
from pynetlab.storage import load_topology, save_topology


class GuiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.recovery_folder = tempfile.TemporaryDirectory()
        self.window = MainWindow(recovery_dir=self.recovery_folder.name)

    def tearDown(self):
        from unittest.mock import patch
        from PySide6.QtWidgets import QMessageBox
        with patch("pynetlab.main_window.QMessageBox.question", return_value=QMessageBox.StandardButton.Discard):
            self.window.close()
        self.recovery_folder.cleanup()

    def test_add_move_connect_edit_and_save(self):
        self.window._add_device("pc")
        self.window._add_device("switch")
        devices = self.window.topology.devices
        pc, switch = devices

        self.window.node_items[pc.id].setPos(50, 75)
        self.assertEqual((pc.x, pc.y), (50.0, 75.0))

        self.window._create_connection(pc.id, switch.id)
        self.assertEqual(len(self.window.topology.cables), 1)
        self.assertEqual(len(self.window.cable_items), 1)

        self.window.scene.clearSelection()
        self.window.node_items[pc.id].setSelected(True)
        self.window.name_edit.setText("Edited PC")
        self.window.ip_edit.setText("10.1.1.10")
        self.window._apply_properties()
        self.assertEqual(pc.name, "Edited PC")
        self.assertEqual(pc.ip_address, "10.1.1.10")

        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "smoke.pynetlab.json")
            save_topology(self.window.topology, path)
            reopened = load_topology(path)
        self.assertEqual(len(reopened.devices), 2)
        self.assertEqual(len(reopened.cables), 1)

    def test_teaching_views_and_filtered_playback(self):
        from pathlib import Path
        from pynetlab.networking import NetworkSimulator
        from pynetlab.commands import CommandProcessor
        from pynetlab.education import MODES
        window=self.window
        window.topology=load_topology(Path(__file__).resolve().parents[1]/"examples"/"20_segmented_campus.json")
        window.simulator=NetworkSimulator(window.topology)
        window.command_processor=CommandProcessor(window.simulator)
        window._rebuild_scene()
        window._refresh_console_devices()
        before=window.topology.to_dict()
        for mode in MODES:
            window.view_mode.setCurrentText(mode)
            self.assertTrue(window.legend.text())
        self.assertEqual(before,window.topology.to_dict())
        window.console_device.setCurrentIndex(window.console_device.findData("a"))
        window.command_edit.setText("ping 192.168.20.10")
        window._run_command()
        self.assertIn("EVENTS",window.last_trace)
        full=len(window.playback.all_events)
        self.assertGreater(full,0)
        window.playback.filter.setCurrentText("802.1Q")
        self.assertGreater(len(window.playback.events),0)
        self.assertLessEqual(len(window.playback.events),full)
        window.playback.step()
        window.playback.filter.setCurrentText("All events")
        self.assertEqual(len(window.playback.events),full)
        window._fit_topology()

    def test_router_console_context_persists(self):
        self.window._add_device("router")
        router=self.window.topology.devices[0]
        self.window.console_device.setCurrentIndex(self.window.console_device.findData(router.id))
        for command in ("interface eth0.10","encapsulation dot1q 10","ip address 192.168.10.1 255.255.255.0","exit"):
            self.window.command_edit.setText(command)
            self.window._run_command()
        self.assertTrue(any(p.name=="eth0.10" and p.ip_address=="192.168.10.1" for p in router.interfaces))

    def test_service_editor_staging(self):
        from pynetlab.service_config import ServiceDialog,PoolEditor,RecordEditor
        from pynetlab.models import Topology
        from pynetlab.dhcp import configure_pools
        from pynetlab.dns import configure_records
        s=Topology().add_device("server")
        dialog=ServiceDialog(s)
        pool=PoolEditor(dict(name="LAN",network="192.168.1.0/24",start="192.168.1.100",end="192.168.1.105",gateway="192.168.1.1"))
        configure_pools(dialog.staged,[pool.value()])
        record=RecordEditor(dict(name="server.test",type="A",value=s.ip_address,ttl=300))
        configure_records(dialog.staged,[record.value()])
        dialog.refresh()
        self.assertEqual(dialog.pool_table.rowCount(),1)
        self.assertEqual(dialog.record_table.rowCount(),1)
        self.assertEqual(s.dhcp_pools,[])
        dialog.dhcp.setChecked(True)
        dialog.save()
        self.assertEqual(len(s.dhcp_pools),1)
        self.assertTrue(s.services["dhcp"])
        self.assertEqual(len(s.dns_records),1)

    def test_service_runtime_and_relay_dialogs(self):
        from pathlib import Path
        from pynetlab.networking import NetworkSimulator
        from pynetlab.service_config import RuntimeDialog,HelperDialog
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"32_campus_network_services.json")
        sim=NetworkSimulator(t)
        self.assertTrue(sim.dhcp_renew("a").success)
        self.assertTrue(sim.dns_lookup("a","web.campus.test")[0].success)
        dialog=RuntimeDialog(sim)
        self.assertEqual(dialog.leases.rowCount(),1)
        self.assertEqual(dialog.cache.rowCount(),1)
        self.assertEqual(dialog.helpers.rowCount(),2)
        helper=HelperDialog(t.get_device("r"))
        helper.fields["r-sub10"].clear()
        helper.save()
        self.assertNotIn("r-sub10",t.get_device("r").dhcp_helpers)
        dialog.refresh()
        self.assertEqual(dialog.helpers.rowCount(),1)

    def test_pool_editor_reservation_and_exclusion(self):
        from pynetlab.service_config import PoolEditor,ServiceDialog
        from pynetlab.dhcp import configure_pools
        from pynetlab.models import Topology
        from pynetlab.networking import NetworkSimulator
        from pynetlab.services import configure_client,configure_services
        t=Topology()
        a=t.add_device("pc")
        b=t.add_device("pc")
        s=t.add_device("server")
        sw=t.add_device("switch")
        for device in (a,b,s): t.connect(device.id,sw.id)
        for device in (a,b): configure_client(device,"dhcp","")
        configure_services(s,{"dhcp":True})
        dialog=ServiceDialog(s)
        editor=PoolEditor(dict(name="LAN",network="192.168.1.0/24",start="192.168.1.100",end="192.168.1.105"))
        editor.exclusions.setPlainText("192.168.1.100-192.168.1.101")
        editor.reservations.setPlainText(a.interfaces[0].mac_address+", 192.168.1.105")
        configure_pools(dialog.staged,[editor.value()])
        dialog.refresh()
        self.assertEqual(s.dhcp_pools,[])
        dialog.save()
        sim=NetworkSimulator(t)
        self.assertTrue(sim.dhcp_renew(a.id).success)
        self.assertEqual(a.ip_address,"192.168.1.105")
        self.assertTrue(sim.dhcp_renew(b.id).success)
        self.assertEqual(b.ip_address,"192.168.1.102")

    def test_service_dialog_cancel(self):
        from pynetlab.service_config import ServiceDialog
        from pynetlab.models import Topology
        from pynetlab.dns import configure_records
        s=Topology().add_device("server")
        dialog=ServiceDialog(s)
        configure_records(dialog.staged,[dict(name="test.example",type="A",value=s.ip_address)])
        dialog.dns_service.setChecked(True)
        dialog.reject()
        self.assertEqual(s.dns_records,[])
        self.assertFalse(s.services["dns"])

    def test_campus_service_playback(self):
        from pathlib import Path
        from pynetlab.networking import NetworkSimulator
        from pynetlab.commands import CommandProcessor
        window=self.window
        window.topology=load_topology(Path(__file__).resolve().parents[1]/"examples"/"32_campus_network_services.json")
        window.simulator=NetworkSimulator(window.topology)
        window.command_processor=CommandProcessor(window.simulator)
        window._rebuild_scene()
        window._refresh_console_devices()
        window.view_mode.setCurrentText("Services")
        window.console_device.setCurrentIndex(window.console_device.findData("a"))
        window.command_edit.setText("ipconfig /renew")
        window._run_command()
        window.playback.filter.setCurrentText("DHCP")
        self.assertGreater(len(window.playback.events),0)
        window.command_edit.setText("ping web.campus.test")
        window._run_command()
        window.playback.filter.setCurrentText("DNS")
        self.assertGreater(len(window.playback.events),0)
        self.assertIn("QTYPE",window.last_trace)
        window.playback.step()

    def test_transport_editor_staging(self):
        from pynetlab.transport_config import TransportDialog
        from pynetlab.models import Topology
        s=Topology().add_device("server")
        dlg=TransportDialog(s)
        dlg.fields["udp_listeners"].setText("9000, 9001")
        dlg.fields["tcp_listeners"].setText("8080")
        dlg.mode.setCurrentText("reno")
        dlg.fields["tcp_mss"].setValue(5)
        self.assertEqual(s.tcp_listeners,[])
        dlg.save()
        self.assertEqual(s.udp_listeners,[9000,9001])
        self.assertEqual(s.tcp_listeners,[8080])
        self.assertEqual(s.tcp_congestion,"reno")
        dlg.fields["udp_listeners"].setText("53")
        with self.assertRaises(ValueError): dlg.save()
        self.assertEqual(s.udp_listeners,[9000,9001])
    def test_transport_editor_cancel(self):
        from pynetlab.transport_config import TransportDialog
        from pynetlab.models import Topology
        s=Topology().add_device("pc")
        dlg=TransportDialog(s)
        dlg.fields["tcp_listeners"].setText("8080")
        dlg.reject()
        self.assertEqual(s.tcp_listeners,[])
    def test_transport_status_empty(self):
        from pynetlab.transport_config import TransportStatus
        dlg=TransportStatus(self.window.simulator)
        self.assertEqual(dlg.connections.rowCount(),0)
        self.assertEqual(dlg.plot.history,[])
    def test_transport_status_campus(self):
        from pathlib import Path
        from pynetlab.transport_config import TransportStatus
        from pynetlab.networking import NetworkSimulator
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"46_campus_transport_services.json")
        sim=NetworkSimulator(t)
        self.assertTrue(sim.dhcp_renew("a").success)
        self.assertTrue(sim.udp_send("a","192.168.30.2",9000,"campus").success)
        self.assertTrue(sim.tcp_connect("a","192.168.30.2",8080).success)
        self.assertTrue(sim.tcp_send("a",1,"x"*40).success)
        dlg=TransportStatus(sim)
        self.assertEqual(dlg.connections.rowCount(),1)
        self.assertEqual(dlg.inbox.rowCount(),1)
        self.assertGreater(len(dlg.plot.history),1)
        self.assertGreater(dlg.history.rowCount(),1)
        dlg.plot.grab()
        self.assertEqual(sim.tcp_connections[1].client_reno.fast_retransmits,1)
    def test_transport_selection(self):
        self.window._add_device("pc")
        self.window._add_device("switch")
        pc,sw=self.window.topology.devices
        self.window.scene.clearSelection()
        self.window.node_items[pc.id].setSelected(True)
        self.assertTrue(self.window.transport_button.isEnabled())
        self.window.scene.clearSelection()
        self.window.node_items[sw.id].setSelected(True)
        self.assertFalse(self.window.transport_button.isEnabled())
        self.window.view_mode.setCurrentText("Transport")
        self.assertIn("UDP",self.window.node_items[pc.id].overlay_label)

    def test_window_diagram_zero_and_reopen(self):
        from pathlib import Path
        from pynetlab.transport_config import TransportStatus
        from pynetlab.networking import NetworkSimulator
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"41_tcp_flow_control.json")
        sim=NetworkSimulator(t)
        self.assertTrue(sim.tcp_connect("a","192.168.1.2",8080).success)
        self.assertTrue(sim.tcp_send("a",1,"Hello, Server!").success)
        dlg=TransportStatus(sim)
        self.assertEqual(dlg.diagram.values[:3],(0,0,4))
        dlg.choice.setCurrentIndex(1)
        self.assertEqual(dlg.diagram.values[3:],(10,10,0))
        dlg.diagram.grab()
        self.assertTrue(sim.tcp_read("s",1,5).success)
        dlg.refresh()
        self.assertEqual(dlg.diagram.values[3:],(10,5,0))
        dlg.choice.setCurrentIndex(0)
        self.assertEqual(dlg.diagram.values[:3],(0,4,4))
        self.assertTrue(sim.tcp_resume("a",1).success)
        dlg.refresh()
        self.assertEqual(dlg.diagram.values[:3],(0,0,0))
    def test_window_diagram_empty(self):
        from pynetlab.transport_config import TransportStatus
        dlg=TransportStatus(self.window.simulator)
        self.assertIsNone(dlg.diagram.values)
        dlg.diagram.grab()

    def test_transport_refresh_preserves_connection_direction(self):
        from pathlib import Path
        from pynetlab.transport_config import TransportStatus
        from pynetlab.networking import NetworkSimulator
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"41_tcp_flow_control.json")
        sim=NetworkSimulator(t)
        self.assertTrue(sim.tcp_connect("a","192.168.1.2",8080).success)
        self.assertTrue(sim.tcp_connect("a","192.168.1.2",8080).success)
        dlg=TransportStatus(sim)
        self.assertEqual(dlg.choice.count(),4)
        for index,key in ((3,(2,"server")),(2,(2,"client")),(1,(1,"server"))):
            dlg.choice.setCurrentIndex(index)
            for _ in range(3):
                dlg.refresh()
                self.assertEqual(tuple(dlg.choice.currentData()),key)
        # When the selected connection disappears, fall back to an existing one.
        del sim.tcp_connections[1]
        dlg.refresh()
        self.assertEqual(tuple(dlg.choice.currentData()),(2,"client"))
        sim.tcp_connections.clear()
        dlg.refresh()
        self.assertIsNone(dlg.choice.currentData())
        self.assertIsNone(dlg.diagram.values)

    def test_window_title_tracks_package_version(self):
        from pathlib import Path
        from unittest.mock import patch
        from pynetlab import display_version
        expected = f"PyNetLab {display_version()}"
        self.assertEqual(self.window.windowTitle(), f"{expected} — Network Simulator")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "version-title.json"
            with patch("pynetlab.main_window.QFileDialog.getSaveFileName", return_value=(str(path), "")):
                self.window._save_project()
            self.assertEqual(self.window.windowTitle(), f"{path.name} — {expected}")
            with patch("pynetlab.main_window.QFileDialog.getOpenFileName", return_value=(str(path), "")):
                self.window._open_project()
            self.assertEqual(self.window.windowTitle(), f"{path.name} — {expected}")
            self.window._new_project()
            self.assertEqual(self.window.windowTitle(), f"{expected} — Network Simulator")

    def test_ospf_route_dialog_and_spf_playback(self):
        from pathlib import Path
        from PySide6.QtWidgets import QListWidget
        from pynetlab.networking import NetworkSimulator
        from pynetlab.commands import CommandProcessor
        from pynetlab.router_config import RouteDialog
        window=self.window
        window.topology=load_topology(Path(__file__).resolve().parents[1]/"examples"/"64_ospf_shortest_path.json")
        window.simulator=NetworkSimulator(window.topology)
        window.command_processor=CommandProcessor(window.simulator)
        window._rebuild_scene()
        window._refresh_console_devices()
        router=window.topology.get_device("r1")
        dialog=RouteDialog(window.topology,router,window.simulator)
        self.assertTrue(any("O 192.168.30.0/24" in w.item(i).text()
                            for w in dialog.findChildren(QListWidget) for i in range(w.count())))
        dialog.reject()
        window.visual_checkbox.setChecked(True)
        window.console_device.setCurrentIndex(window.console_device.findData("r1"))
        window.command_edit.setText("show ip ospf spf")
        window._run_command()
        window.playback.filter.setCurrentText("OSPF")
        self.assertEqual(len(window.playback.events),3)
        self.assertIn("distance 20",window.last_trace)
        window.playback.step()


    def test_advanced_router_editor_accept_cancel(self):
        from pathlib import Path
        from pynetlab.networking import NetworkSimulator
        from pynetlab.advanced_dialog import AdvancedDialog
        from pynetlab.advanced_config import snapshot
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"64_ospf_shortest_path.json")
        sim=NetworkSimulator(t)
        router=t.get_device("r1")
        before=snapshot(router)
        dialog=AdvancedDialog(sim,router)
        table=dialog.fields["ospf_interfaces"].table
        row=next(i for i in range(table.rowCount()) if table.cellWidget(i,0).currentText()=="eth2")
        table.item(row,1).setText("5")
        dialog.reject()
        self.assertEqual(snapshot(router),before)
        dialog=AdvancedDialog(sim,router)
        table=dialog.fields["ospf_interfaces"].table
        table.item(row,1).setText("5")
        dialog.save()
        self.assertEqual(dialog.result(),1)
        self.assertEqual(dialog.changed,{"ospf"})
        self.assertEqual(sim.lookup_route(router,"192.168.30.10")[3],6)

    def test_advanced_switch_editor_and_invalid_atomic(self):
        from pathlib import Path
        from unittest.mock import patch
        from PySide6.QtCore import Qt
        from pynetlab.networking import NetworkSimulator
        from pynetlab.advanced_dialog import AdvancedDialog
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"63_dynamic_arp_inspection.json")
        sim=NetworkSimulator(t)
        sw=t.get_device("sw")
        dialog=AdvancedDialog(sim,sw)
        before=t.to_dict()
        dialog.fields["inspection"].item(0).setCheckState(Qt.CheckState.Unchecked)
        table=dialog.fields["arp_static"].table
        old=table.item(0,1).text()
        table.item(0,1).setText("invalid")
        with patch("pynetlab.advanced_dialog.QMessageBox.warning"):
            dialog.save()
        self.assertEqual(t.to_dict(),before)
        table.item(0,1).setText(old)
        dialog.save()
        self.assertEqual(sw.arp_security["inspection"],[])
        self.assertEqual(dialog.changed,{"arp_security"})

    def test_advanced_dashboard_tracks_traffic_and_project(self):
        from pathlib import Path
        from pynetlab.networking import NetworkSimulator
        from pynetlab.advanced_dialog import AdvancedStatus
        from pynetlab.models import Topology
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"61_pat_shared_address.json")
        self.window.topology=t
        self.window.simulator=NetworkSimulator(t)
        dialog=AdvancedStatus(lambda:self.window.simulator,self.window)
        dialog.device.setCurrentIndex(dialog.device.findData("r"))
        self.assertIn("Active mappings: 0",dialog.views["NAT/PAT"].toPlainText())
        self.assertTrue(self.window.simulator.udp_send("a","192.168.30.2",9000,"hello",9001).success)
        dialog.refresh()
        self.assertIn("Active mappings: 1",dialog.views["NAT/PAT"].toPlainText())
        self.window.simulator=NetworkSimulator(Topology())
        dialog.refresh()
        self.assertIn("Add a router",dialog.views["Status"].toPlainText())
        dialog.close()

    def test_advanced_inspector_availability(self):
        window=self.window
        self.assertFalse(window.advanced_button.isEnabled())
        window._add_device("router")
        self.assertTrue(window.advanced_button.isEnabled())
        window._add_device("switch")
        self.assertTrue(window.advanced_button.isEnabled())
        window._add_device("pc")
        self.assertFalse(window.advanced_button.isEnabled())


    def test_spf_explorer_steps_and_recalculation(self):
        from pathlib import Path
        from pynetlab.networking import NetworkSimulator
        from pynetlab.spf_dialog import SPFDialog
        t=load_topology(Path(__file__).resolve().parents[1]/"examples"/"64_ospf_shortest_path.json")
        sim=NetworkSimulator(t)
        dialog=SPFDialog(lambda:sim)
        dialog.source.setCurrentIndex(dialog.source.findData("r1"))
        self.assertEqual(dialog.slider.value(),0)
        dialog.next.click()
        self.assertEqual(dialog.slider.value(),1)
        self.assertEqual(dialog.nodes.item(2,1).text(),"30")
        dialog.next.click()
        self.assertEqual(dialog.nodes.item(2,1).text(),"20")
        self.assertEqual(dialog.nodes.item(2,3).text(),"Router 2 (2.2.2.2)")
        self.assertTrue(dialog.graph.canvas.items())
        dialog.back.click()
        self.assertEqual(dialog.nodes.item(2,1).text(),"30")
        dialog.last.click()
        self.assertFalse(dialog.next.isEnabled())
        router=t.get_device("r1")
        router.ospf["interfaces"][router.interfaces[2].id]["cost"]=5
        dialog.recalculate()
        self.assertEqual(dialog.slider.value(),0)
        self.assertTrue(any(dialog.compare.item(i,3).text()=="-15" for i in range(dialog.compare.rowCount())))
        dialog.close()

    def test_spf_explorer_empty_and_export(self):
        from pathlib import Path
        from unittest.mock import patch
        from pynetlab.networking import NetworkSimulator
        from pynetlab.models import Topology
        from pynetlab.spf_dialog import SPFDialog
        sim=NetworkSimulator(Topology())
        dialog=SPFDialog(lambda:sim)
        self.assertFalse(dialog.export_button.isEnabled())
        self.assertIn("No eligible",dialog.summary.text())
        sim=NetworkSimulator(load_topology(Path(__file__).resolve().parents[1]/"examples"/"67_dijkstra_explorer.json"))
        dialog.recalculate()
        self.assertTrue(dialog.export_button.isEnabled())
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"steps.csv"
            with patch("pynetlab.spf_dialog.QFileDialog.getSaveFileName",return_value=(str(path),"")):
                dialog.export()
            self.assertIn("relaxation",path.read_text(encoding="utf-8"))
        dialog.close()

    def test_spf_explorer_menu_integration(self):
        from pathlib import Path
        from pynetlab.networking import NetworkSimulator
        window=self.window
        window.topology=load_topology(Path(__file__).resolve().parents[1]/"examples"/"64_ospf_shortest_path.json")
        window.simulator=NetworkSimulator(window.topology)
        window._rebuild_scene()
        window.scene.clearSelection()
        window.node_items["r2"].setSelected(True)
        window._show_spf_explorer()
        self.assertEqual(window.spf_explorer.source.currentData(),"r2")
        self.assertEqual(window.spf_explorer.run.root,"r2")
        window.spf_explorer.close()


if __name__ == "__main__":
    unittest.main()




class WelcomeGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from PySide6.QtCore import QSettings
        self.folder = tempfile.TemporaryDirectory()
        self.settings = QSettings(os.path.join(self.folder.name, "settings.ini"), QSettings.Format.IniFormat)
        self.window = MainWindow(settings=self.settings, recovery_dir=self.folder.name)

    def tearDown(self):
        from unittest.mock import patch
        from PySide6.QtWidgets import QMessageBox
        with patch("pynetlab.main_window.QMessageBox.question", return_value=QMessageBox.StandardButton.Discard):
            self.window.close()
        self.folder.cleanup()

    def test_search_category_and_choice(self):
        from pynetlab.welcome import WelcomeDialog
        dialog = WelcomeDialog(self.settings, self.window)
        self.assertEqual(dialog.results.count(), 76)
        dialog.search.setText("67")
        self.assertEqual(dialog.results.count(), 1)
        self.assertIn("Dijkstra", dialog.results.item(0).text())
        dialog.category.setCurrentIndex(dialog.category.findText("Ethernet and ARP"))
        self.assertEqual(dialog.results.count(), 0)
        self.assertFalse(dialog.open_lab.isEnabled())
        dialog.category.setCurrentIndex(0)
        dialog.open_lab.click()
        self.assertEqual(dialog.choice[0], "lab")
        self.assertTrue(dialog.choice[1].endswith("67_dijkstra_explorer.json"))

    def test_working_copy_save_and_recent_projects(self):
        from pathlib import Path
        from unittest.mock import patch
        from pynetlab.lab_catalog import discover_labs
        from pynetlab.welcome import WelcomeDialog
        source = discover_labs()[0].path
        before = source.read_bytes()
        self.assertTrue(self.window._load_project(source))
        self.assertIsNone(self.window.current_file)
        self.assertIn("working copy", self.window.windowTitle())
        self.assertTrue(self.window.topology.devices)
        with patch("pynetlab.main_window.QFileDialog.getSaveFileName", return_value=(str(source), "")), \
             patch("pynetlab.main_window.QMessageBox.warning") as warning:
            self.window._save_project()
            warning.assert_called_once()
        self.assertEqual(source.read_bytes(), before)
        dest = Path(self.folder.name) / "working.json"
        with patch("pynetlab.main_window.QFileDialog.getSaveFileName", return_value=(str(dest), "")):
            self.window._save_project()
        self.assertEqual(self.window.current_file, dest)
        self.assertEqual(source.read_bytes(), before)
        self.assertTrue(dest.exists())
        dialog = WelcomeDialog(self.settings, self.window)
        self.assertEqual(dialog.recent.count(), 1)
        dialog.recent.setCurrentRow(0)
        dialog.reopen.click()
        self.assertEqual(dialog.choice[0], "recent")
        self.assertEqual(Path(dialog.choice[1]).resolve(), dest.resolve())

    def test_cancel_replacement_and_startup_preference(self):
        from unittest.mock import patch
        from PySide6.QtWidgets import QMessageBox
        from pynetlab.lab_catalog import discover_labs
        from pynetlab.welcome import WelcomeDialog
        self.window._add_device("pc")
        original = self.window.topology
        with patch("pynetlab.main_window.QMessageBox.question", return_value=QMessageBox.StandardButton.No):
            self.assertFalse(self.window._load_project(discover_labs()[1].path))
        self.assertIs(self.window.topology, original)
        dialog = WelcomeDialog(self.settings, self.window)
        self.assertTrue(dialog.startup.isChecked())
        dialog.startup.setChecked(False)
        dialog.reject()
        self.assertFalse(self.window.show_welcome_at_startup())

    def test_editor_history_and_dirty_after_save(self):
        from pathlib import Path
        from unittest.mock import patch
        w = self.window
        w._add_device("pc")
        w._add_device("switch")
        ids = [d.id for d in w.topology.devices]
        w._create_connection(*ids)
        self.assertTrue(w.history.dirty)
        self.assertIn("*", w.windowTitle())
        w._undo()
        self.assertFalse(w.topology.cables)
        w._redo()
        self.assertEqual(len(w.topology.cables), 1)
        path = Path(self.folder.name) / "saved.json"
        with patch("pynetlab.main_window.QFileDialog.getSaveFileName", return_value=(str(path), "")):
            self.assertTrue(w._save_project())
        self.assertFalse(w.history.dirty)
        w._undo()
        self.assertTrue(w.history.dirty)
        w._redo()
        self.assertFalse(w.history.dirty)
        self.assertNotIn("*", w.windowTitle())
        self.assertEqual(load_topology(path).to_dict(), w.topology.to_dict())

    def test_drag_grouped_and_redo_invalidated(self):
        w = self.window
        w._add_device("pc")
        device = w.topology.devices[0]
        original = (device.x, device.y)
        w._begin_drag()
        w.node_items[device.id].setPos(10, 20)
        w.node_items[device.id].setPos(30, 40)
        w._end_drag()
        w._undo()
        restored = w.topology.get_device(device.id)
        self.assertEqual((restored.x, restored.y), original)
        w._redo()
        restored = w.topology.get_device(device.id)
        self.assertEqual((restored.x, restored.y), (30, 40))
        w._undo()
        w._add_device("server")
        self.assertFalse(w.history.can_redo)

    def test_snapshot_recovery_and_discard_cancel(self):
        from unittest.mock import patch
        from PySide6.QtWidgets import QMessageBox
        from pynetlab.recovery import RecoveryStore
        from pynetlab.models import Topology
        store = RecoveryStore(self.folder.name)
        topology = Topology()
        topology.add_device("server")
        store.write(topology)
        with patch("pynetlab.main_window.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
            self.assertTrue(self.window._offer_recovery(startup=True))
        self.assertTrue(self.window.history.dirty)
        self.assertIsNone(self.window.current_file)
        self.assertEqual(self.window.topology.to_dict(), topology.to_dict())
        self.assertTrue(self.window.recovery.path.exists())
        self.assertFalse(store.path.exists())
        with patch("pynetlab.main_window.QMessageBox.question", return_value=QMessageBox.StandardButton.Cancel):
            self.assertFalse(self.window.close())
        self.assertTrue(self.window.recovery.path.exists())
        with patch("pynetlab.main_window.QMessageBox.question", return_value=QMessageBox.StandardButton.Discard):
            self.assertTrue(self.window.close())
        self.assertFalse(self.window.recovery.path.exists())

    def test_command_configuration_is_undoable_and_runtime_not_saved(self):
        w = self.window
        w._add_device("pc")
        before = w.topology.to_dict()
        w.command_edit.setText("ipconfig")
        w._run_command()
        self.assertEqual(w.topology.to_dict(), before)
        w.command_edit.setText("dns-server 192.168.1.2")
        w._run_command()
        after = w.topology.to_dict()
        self.assertNotEqual(after, before)
        w._undo()
        self.assertEqual(w.topology.to_dict(), before)
        self.assertIsNone(w.last_trace)
        w._redo()
        self.assertEqual(w.topology.to_dict(), after)
        w._undo()
        w._undo()
        self.assertFalse(w.topology.devices)

    def test_ipv6_editor_commit_and_cancel(self):
        from PySide6.QtCore import Qt
        from pynetlab.ipv6_dialog import IPv6Dialog
        self.window._add_device("pc")
        device=self.window.topology.devices[0]
        dialog=IPv6Dialog(device,self.window)
        dialog.table.item(0,1).setCheckState(Qt.CheckState.Checked)
        dialog.table.item(0,2).setText("2001:db8::10/64")
        dialog.reject()
        self.assertFalse(device.ipv6)
        dialog=IPv6Dialog(device,self.window)
        dialog.table.item(0,1).setCheckState(Qt.CheckState.Checked)
        dialog.table.item(0,2).setText("2001:db8::10/64")
        dialog.save()
        self.assertEqual(device.ipv6["interfaces"][device.interfaces[0].id],"2001:db8::10/64")

    def test_ipv6_view_and_console_playback(self):
        from pynetlab.lab_catalog import discover_labs
        self.assertTrue(self.window._load_project(next(l.path for l in discover_labs() if l.number=="68")))
        self.window.view_mode.setCurrentText("IPv6")
        self.assertIn("2001:db8",self.window.node_items[self.window.topology.devices[0].id].overlay_label)
        self.window.command_edit.setText("ping6 2001:db8:1::11")
        self.window._run_command()
        self.assertIn("Reply from",self.window.console_output.toPlainText())
        self.assertTrue(any(e.frame and e.frame.ip_version==6 for e in self.window.simulator.events))

    def test_classroom_student_check_edit_and_export(self):
        from unittest.mock import patch
        from pathlib import Path
        from pynetlab.lab_catalog import discover_labs
        w=self.window
        self.assertTrue(w._load_project(next(l.path for l in discover_labs() if l.number=="72")))
        dock=w.activity_dock
        self.assertEqual(dock.mode.currentText(),"Student view")
        self.assertTrue(dock.author.isHidden())
        self.assertEqual(dock.table.rowCount(),3)
        dock.run_checks()
        self.assertIn("0/100",dock.score.text())
        w.topology.devices[1].ip_address="192.168.1.11"
        w._record_edit()
        self.assertIsNone(dock.result)
        dock.run_checks()
        self.assertIn("100/100",dock.score.text())
        path=Path(self.folder.name)/"report.txt"
        dock.student.setText("Student A")
        with patch("pynetlab.activity_dialog.QFileDialog.getSaveFileName",return_value=(str(path),"")):
            dock.export_report()
        self.assertIn("Score: 100/100",path.read_text())
        dock.mode.setCurrentIndex(1)
        self.assertFalse(dock.author.isHidden())
        self.assertIn("IPv4 interface address",dock.table.item(0,0).text())
        w._undo()
        self.assertIsNone(dock.result)
        dock.run_checks()
        self.assertIn("0/100",dock.score.text())

    def test_classroom_authoring_staged_and_undo(self):
        from unittest.mock import patch
        from pynetlab.activity_dialog import ActivityEditor, ObjectiveEditor
        w=self.window
        w._add_device("pc")
        editor=ActivityEditor(w.topology,w)
        editor.title.setText("Practice")
        editor.instructions.setPlainText("Configure the first PC.")
        objective=ObjectiveEditor(w.topology,parent=editor)
        objective.label.setText("Configure address")
        objective.value.setText("192.168.1.10/24")
        objective.save()
        self.assertIsNotNone(objective.result)
        with patch("pynetlab.activity_dialog.ObjectiveEditor",return_value=objective) as factory:
            objective.exec=lambda: 1
            editor.add()
        editor.save()
        self.assertIsNone(w.topology.activity)
        self.assertEqual(editor.result["title"],"Practice")
        w.activity_dock.mode.setCurrentIndex(1)
        with patch("pynetlab.activity_dialog.ActivityEditor",return_value=editor):
            editor.exec=lambda: 1
            w.activity_dock.author_activity()
        self.assertEqual(w.topology.activity["title"],"Practice")
        w._undo()
        self.assertIsNone(w.topology.activity)
        w._redo()
        self.assertEqual(w.topology.activity["title"],"Practice")

    def test_diagnostic_timeline_search_seek_and_export(self):
        from unittest.mock import patch
        from pathlib import Path
        from pynetlab.lab_catalog import discover_labs
        w=self.window
        self.assertTrue(w._load_project(next(l.path for l in discover_labs() if l.number=="68")))
        w.visual_checkbox.setChecked(False)
        w.command_edit.setText("ping6 2001:db8:1::11")
        w._run_command()
        dock=w.playback
        self.assertTrue(dock.all_events)
        self.assertTrue(dock.isHidden())
        w._show_diagnostics()
        self.assertFalse(dock.isHidden())
        dock.search.setText("Neighbor Solicitation")
        self.assertTrue(dock.events)
        self.assertTrue(all("Neighbor Solicitation" in e.message or (e.frame and "Neighbor Solicitation" in e.frame.payload) for e in dock.events))
        dock.select_event(0)
        self.assertIn("filtered 1/",dock.position.text())
        self.assertEqual(dock.inspector.tree.topLevelItemCount(),7)
        dock.search.clear()
        dock.scrub.setValue(len(dock.events))
        self.assertEqual(dock.index,len(dock.events)-1)
        dock.previous()
        self.assertEqual(dock.index,len(dock.events)-2)
        path=Path(self.folder.name)/"timeline.csv"
        with patch("pynetlab.playback.QFileDialog.getSaveFileName",return_value=(str(path),"")):
            dock.export_timeline()
        self.assertIn("Event order,Kind,Protocol",path.read_text())
        dock.search.setText("impossible query xyz")
        self.assertFalse(dock.events)
        self.assertFalse(dock.scrub.isEnabled())

    def test_inspector_select_field_and_clear(self):
        from pynetlab.diagnostic_dialog import PacketInspector
        from pynetlab.networking import EthernetFrame, SimulationEvent
        p=PacketInspector()
        p.show_event(SimulationEvent("transmit","ARP",frame=EthernetFrame(
            "02:00:00:00:00:01","ff:ff:ff:ff:ff:ff","ARP request","10.0.0.1","10.0.0.2")))
        root=p.tree.topLevelItem(5)
        ethernet=root.child(0)
        item=ethernet.child(0)
        p.tree.setCurrentItem(item)
        self.assertIn("Hex: 0xFFFFFFFFFFFF",p.field.toPlainText())
        self.assertIn("Width: 48 bits",p.field.toPlainText())
        p.show_event(None)
        self.assertIn("No packet fields",p.field.toPlainText())

    def test_subnet_calculator_examples_and_invalid_input(self):
        from pynetlab.diagnostic_dialog import SubnetCalculator
        dialog=SubnetCalculator(self.window)
        self.assertIn("192.168.1.64/26",dialog.output.toPlainText())
        dialog.ipv6_example()
        self.assertIn("Same subnet",dialog.output.toPlainText())
        self.assertIn("18,446,744,073,709,551,616",dialog.output.toPlainText())
        dialog.address.setText("broken")
        dialog.calculate()
        self.assertTrue(dialog.error.text())
        self.assertFalse(dialog.output.toPlainText())

    def test_distribution_smoke_from_source(self):
        from pynetlab.app import distribution_smoke
        from pynetlab.resources import resource_path
        from PySide6.QtGui import QIcon
        from pynetlab import __version__
        app=self.app
        previous=app.windowIcon()
        app.setWindowIcon(QIcon(str(resource_path("assets","pynetlab.png"))))
        try:
            result=distribution_smoke(app)
            self.assertEqual(result["status"],"passed")
            self.assertEqual(result["version"],__version__)
            self.assertEqual(result["labs"],76)
        finally:
            app.setWindowIcon(previous)

    def test_keyboard_topology_selection_and_toggle(self):
        from unittest.mock import patch
        from pynetlab.lab_catalog import discover_labs
        w = self.window
        self.assertTrue(w._load_project(next(l.path for l in discover_labs() if l.number == "02")))
        choose_first = lambda parent, title, label, items, *args: (items[0], True)
        with patch("pynetlab.main_window.QInputDialog.getItem", side_effect=choose_first):
            w._select_device_by_name()
            device = w.topology.devices[0]
            self.assertTrue(w.node_items[device.id].isSelected())
            self.assertEqual(w.console_device.currentData(), device.id)
            self.assertIn(device.name, w.selected_label.text())
            w._select_link_by_name()
            cable = w.topology.cables[0]
            self.assertTrue(w.cable_items[cable.id].isSelected())
            self.assertIn("enabled", w.selected_label.text())
        w._toggle_link()
        self.assertFalse(cable.enabled)
        self.assertIn("disabled", w.selected_label.text())
        w._undo()
        self.assertTrue(w.topology.cables[0].enabled)

    def test_connect_by_name_and_cancel(self):
        from unittest.mock import patch
        w = self.window
        w._add_device("pc")
        w._add_device("pc")
        before = w.topology.to_dict()
        with patch("pynetlab.main_window.QInputDialog.getItem", return_value=("", False)):
            w._connect_by_name()
        self.assertEqual(before, w.topology.to_dict())
        choose_first = lambda parent, title, label, items, *args: (items[0], True)
        with patch("pynetlab.main_window.QInputDialog.getItem", side_effect=choose_first):
            w._connect_by_name()
        self.assertEqual(len(w.topology.cables), 1)
        self.assertEqual(w.topology.cables[0].source_id, w.topology.devices[0].id)
        self.assertEqual(w.topology.cables[0].target_id, w.topology.devices[1].id)

    def test_learning_guides_and_accessible_controls(self):
        from PySide6.QtWidgets import QTextBrowser
        w = self.window
        w.show()
        guide = w._show_learning_guide("Student workbook", "STUDENT_WORKBOOK.md")
        self.assertTrue(guide.isVisible())
        self.assertFalse(guide.isModal())
        browser = guide.findChild(QTextBrowser)
        self.assertIn("Exercise 14", browser.toPlainText())
        guide.close()
        self.assertFalse(guide.isVisible())
        self.assertIs(w._show_learning_guide("Student workbook", "STUDENT_WORKBOOK.md"), guide)
        guide.close()
        w.console_dock.hide()
        w._focus_console()
        self.assertFalse(w.console_dock.isHidden())
        for control in (w.view, w.command_edit, w.console_device,
                        w.playback.timeline, w.playback.inspector.tree, w.activity_dock.table):
            self.assertTrue(control.accessibleName())
