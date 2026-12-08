import pytest
from src.rag.parameter_normalizer import ParameterNormalizer
from src.validation.gns3_validator import GNS3Validator
from src.schemas.intent import DeviceIntent, StructuredIntent


def test_parameter_normalizer_cisco_bgp_dampening():
    cfg = (
        "router bgp 65001\n"
        "bgp dampening half-life 900 reuse 750 suppress 2000\n"
        "neighbor 10.0.0.2 remote-as 65002\n"
    )
    processed = ParameterNormalizer.post_process_config(cfg, vendor="cisco")
    assert "bgp dampening 15 750 2000 60" in processed
    assert "half-life" not in processed


def test_parameter_normalizer_fast_reroute():
    cfg = (
        "interface Ethernet0/1\n"
        "ip ospf fast-reroute per-prefix protection\n"
        "fast-reroute per-prefix protection\n"
    )
    processed = ParameterNormalizer.post_process_config(cfg, vendor="cisco")
    assert "fast-reroute per-prefix enable prefix-priority low" in processed
    assert "ip ospf fast-reroute per-prefix candidate lfa" in processed
    assert "protection" not in processed


def test_parameter_normalizer_passive_interface():
    cfg = (
        "ipv6 router ospf 1\n"
        "passive-interface Loopback 0\n"
    )
    processed = ParameterNormalizer.post_process_config(cfg, vendor="cisco")
    assert "passive-interface Loopback0" in processed


def test_parameter_normalizer_gre_and_bfd():
    cfg = (
        "interface Tunnel0\n"
        " tunnel mode gre\n"
        "interface Ethernet0/1\n"
        " bfd interval 300 min_rx 300\n"
    )
    processed = ParameterNormalizer.post_process_config(cfg, vendor="cisco")
    assert "tunnel mode gre ip" in processed
    assert "bfd interval 300 min_rx 300 multiplier 3" in processed


def test_detect_vendor():
    # Cisco
    assert GNS3Validator._detect_vendor("Cisco_Router", "router ospf 1") == "cisco"
    # Juniper
    assert GNS3Validator._detect_vendor("JuniperRouter", "set interfaces ge-0/0/0") == "juniper"
    assert GNS3Validator._detect_vendor("Device", "set protocols bgp local-as 65001") == "juniper"
    # FRR
    assert GNS3Validator._detect_vendor("FRR_Linux", "router ospf") == "frr"
    assert GNS3Validator._detect_vendor("Device", "interface eth0\n ip address 10.50.1.1/24\nospf router-id 1.1.1.1") == "frr"


def test_resolve_config_node_mapping_exact():
    v = GNS3Validator.__new__(GNS3Validator)
    configs = {"Device": "router ospf 1\n"}
    nodes = {"Device": "node-uuid-1"}
    mapping = v._resolve_config_node_mapping(configs, nodes)
    assert len(mapping) == 1
    assert mapping[0] == ("Device", "Device", "node-uuid-1", "cisco")


def test_resolve_config_node_mapping_single_node_fallback():
    v = GNS3Validator.__new__(GNS3Validator)
    configs = {"Router1": "router ospf 1\n"}
    nodes = {"Device": "node-uuid-1"}
    mapping = v._resolve_config_node_mapping(configs, nodes)
    assert len(mapping) == 1
    assert mapping[0] == ("Router1", "Device", "node-uuid-1", "cisco")


def test_resolve_config_node_mapping_multi_vendor():
    v = GNS3Validator.__new__(GNS3Validator)
    configs = {
        "Cisco_Router": "router bgp 65001\n",
        "FRR_Linux": "router bgp 65003\nospf router-id 1.1.1.1\n",
        "Juniper_Router": "set protocols bgp local-as 65002\n",
    }
    nodes = {
        "Cisco_Device": "node-uuid-cisco",
        "FRR_Device": "node-uuid-frr",
        "Juniper_Device": "node-uuid-juniper",
    }
    mapping = v._resolve_config_node_mapping(configs, nodes)
    assert len(mapping) == 3
    mapping_dict = {cfg_k: (node_k, nid, vendor) for cfg_k, node_k, nid, vendor in mapping}
    assert mapping_dict["Cisco_Router"] == ("Cisco_Device", "node-uuid-cisco", "cisco")
    assert mapping_dict["FRR_Linux"] == ("FRR_Device", "node-uuid-frr", "frr")
    assert mapping_dict["Juniper_Router"] == ("Juniper_Device", "node-uuid-juniper", "juniper")


def test_resolve_config_node_mapping_device_numbered():
    v = GNS3Validator.__new__(GNS3Validator)
    configs = {
        "Device-1": "router ospf 1\nnetwork 10.0.0.0 0.0.0.255 area 0\n",
        "Device-2": "set protocols ospf area 0.0.0.0 interface ge-0/0/0\n",
    }
    nodes = {
        "Cisco_Device": "node-uuid-cisco",
        "Juniper_Device": "node-uuid-juniper",
    }
    mapping = v._resolve_config_node_mapping(configs, nodes)
    assert len(mapping) == 2
    mapping_dict = {cfg_k: (node_k, nid, vendor) for cfg_k, node_k, nid, vendor in mapping}
    assert mapping_dict["Device-1"] == ("Cisco_Device", "node-uuid-cisco", "cisco")
    assert mapping_dict["Device-2"] == ("Juniper_Device", "node-uuid-juniper", "juniper")
