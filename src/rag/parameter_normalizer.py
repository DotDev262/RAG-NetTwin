import abc
import ipaddress
import re
from typing import Any


class BaseVendorNormalizer(abc.ABC):
    """
    Abstract base class for vendor-specific configuration normalization.
    """

    @abc.abstractmethod
    def normalize_ip_parameters(self, parameters: dict[str, Any]) -> str:
        """Scan parameters and generate vendor-specific hints."""

    @abc.abstractmethod
    def post_process_config(self, config: str) -> str:
        """Fix common vendor-specific syntactic errors in the final configuration."""


class CiscoNormalizer(BaseVendorNormalizer):
    """
    Cisco-specific configuration normalizer.
    """

    def normalize_ip_parameters(self, parameters: dict[str, Any]) -> str:
        hints = []
        for key, val in parameters.items():
            if not isinstance(val, str):
                continue

            ipv4_match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})/(\d+)", val)
            ipv6_match = re.search(r"([0-9a-fA-F:]+)/(\d+)", val)
            match = ipv4_match or ipv6_match

            if match:
                ip_base = match.group(1)
                prefix = match.group(2)

                try:
                    ipaddress.ip_address(ip_base)
                    net = ipaddress.ip_network(f"{ip_base}/{prefix}", strict=False)
                    mask = str(net.netmask)
                    wildcard = str(net.hostmask)

                    if net.version == 6:
                        hints.append(
                            f"For '{key}': Use IPv6 CIDR notation {ip_base}/{prefix} directly, or subnet mask {mask} / wildcard mask {wildcard} if required by the context."
                        )
                    else:
                        hints.append(
                            f"For '{key}': Use IP {ip_base} with wildcard mask {wildcard} (for ACLs/OSPF) or subnet mask {mask} (for interfaces)."
                        )
                except Exception:
                    pass

        if not hints:
            hints.append(
                "Defaults: Use 'Ethernet0/0' for interfaces if none specified."
            )

        return "\n### SYNTACTIC FORMATTING HINTS ###\n" + "\n".join(hints) + "\n"

    def post_process_config(self, config: str) -> str:
        # 0. Strip unwanted deletion 'no' commands at the global level and their nested blocks
        lines = config.splitlines()
        cleaned_lines = []
        skip_indented = False
        deletion_targets = {
            "class-map",
            "policy-map",
            "interface",
            "ip nat",
            "flow",
            "router",
            "access-list",
            "crypto",
            "ip access-list",
        }
        for line in lines:
            stripped = line.strip()
            if skip_indented and (line.startswith(" ") or line.startswith("\t")):
                continue
            else:
                skip_indented = False

            is_deletion = False
            if stripped.lower().startswith("no "):
                cmd_part = stripped[3:].strip().lower()
                if any(cmd_part.startswith(target) for target in deletion_targets):
                    is_deletion = True

            if is_deletion:
                skip_indented = True
                continue

            cleaned_lines.append(line)
        processed = "\n".join(cleaned_lines)

        def replace_cidr(match):
            prefix_cmd = match.group(1)  # e.g., "ip route" or "ipv6 route"
            ip = match.group(2)
            prefix = match.group(3)
            try:
                # Dynamic subnet mask calculation using ipaddress library
                net = ipaddress.ip_network(f"{ip}/{prefix}", strict=False)
                if net.version == 6:
                    return f"{prefix_cmd} {ip}/{prefix}"
                else:
                    return f"{prefix_cmd} {ip} {net.netmask}"
            except Exception:
                if ":" in ip:
                    return f"{prefix_cmd} {ip}/{prefix}"
                return f"{prefix_cmd} {ip} 255.255.255.0"

        # 1. Fix 'ip route 10.0.0.0/24 ...' -> 'ip route 10.0.0.0 255.255.255.0 ...'
        # and keep 'ipv6 route 2001:db8::/64 ...' as is
        processed = re.sub(
            r"\b((?:ip|ipv6) route\s+([0-9a-fA-F.:]+))/(\d+)",
            replace_cidr,
            processed,
            flags=re.IGNORECASE,
        )

        # 2. Fix interface abbreviations and map to IOU-compatible names (EthernetX/Y)
        interface_maps = {
            r"GigabitEthernet": r"Ethernet",
            r"Gig": r"Ethernet",
            r"Gi": r"Ethernet",
            r"TenGigabitEthernet": r"Ethernet",
            r"Ten": r"Ethernet",
            r"Te": r"Ethernet",
            r"FastEthernet": r"Ethernet",
            r"Fa": r"Ethernet",
        }
        for short, full in interface_maps.items():
            pattern = rf"\b{short}(\s*\d+(?:/\d+)*)"
            processed = re.sub(pattern, rf"{full}\1", processed, flags=re.IGNORECASE)

        # Convert three-tier interfaces (e.g. Ethernet1/0/24) to two-tier (Ethernet0/0)
        def map_three_tier_interface(match):
            full_name = match.group(1)
            port = int(match.group(4))
            mapped_port = port % 4
            return f"{full_name}0/{mapped_port}"

        processed = re.sub(
            r"\b(Ethernet)(\d+)/(\d+)/(\d+)\b",
            map_three_tier_interface,
            processed,
            flags=re.IGNORECASE,
        )

        # Fix standard ACL syntax: 'access-list <1-99> permit/deny ip ...' -> 'access-list <1-99> permit/deny ...'
        processed = re.sub(
            r"\b(access-list\s+[1-9]\d?\s+(?:permit|deny))\s+ip\b",
            r"\1",
            processed,
            flags=re.IGNORECASE,
        )

        # 3. Clean up QoS 'type qos' and 'type traffic' (NX-OS/XR leakage)
        processed = re.sub(
            r"(class-map|class|policy-map|service-policy)\s+type\s+(traffic|qos)(?:\s+|$)",
            r"\1 ",
            processed,
            flags=re.IGNORECASE,
        )

        # 4. Normalize DSCP values to numeric
        dscp_map = {
            "cs6": "48",
            "ef": "46",
            "cs7": "56",
            "af11": "10",
            "af21": "18",
            "af31": "26",
            "af41": "34",
        }
        for name, num in dscp_map.items():
            processed = re.sub(
                rf"\bset dscp {name}\b",
                f"set dscp {num}",
                processed,
                flags=re.IGNORECASE,
            )

        # 5. Structural Repair for Cisco QoS
        if "policy-map" in processed and "set dscp" in processed:
            cm_match = re.search(
                r"\bclass-map\s+(?:match-all|match-any|)\s*(\S+)", processed
            )
            acl_match = re.search(
                r"\b(?:ip\s+access-list\s+\S+\s+|access-list\s+)(\d+|\S+)", processed
            )

            if cm_match:
                cm_name = cm_match.group(1)

                lines_cm = processed.splitlines()
                repaired_lines_cm = []
                in_class_map = False
                class_map_has_match = False

                for line in lines_cm:
                    stripped = line.strip()
                    if stripped.startswith("class-map "):
                        in_class_map = True
                        class_map_has_match = False
                    elif in_class_map and (
                        line.startswith(" ") or line.startswith("\t")
                    ):
                        if stripped.startswith("match "):
                            class_map_has_match = True
                    elif in_class_map:
                        if not class_map_has_match:
                            match_val = acl_match.group(1) if acl_match else "101"
                            match_type = (
                                "access-group"
                                if match_val.isdigit()
                                else "access-group name"
                            )
                            repaired_lines_cm.append(f" match {match_type} {match_val}")
                        in_class_map = False

                    repaired_lines_cm.append(line)

                if in_class_map and not class_map_has_match:
                    match_val = acl_match.group(1) if acl_match else "101"
                    match_type = (
                        "access-group" if match_val.isdigit() else "access-group name"
                    )
                    repaired_lines_cm.append(f" match {match_type} {match_val}")

                processed = "\n".join(repaired_lines_cm)

                lines_pm = processed.splitlines()
                repaired_lines_pm = []
                in_policy_map = False
                in_class = False

                for line in lines_pm:
                    stripped = line.strip()
                    if stripped.startswith("policy-map "):
                        in_policy_map = True
                        in_class = False
                    elif in_policy_map:
                        if stripped.startswith("class "):
                            in_class = True
                        elif (
                            stripped.startswith("set ")
                            or stripped.startswith("bandwidth ")
                            or stripped.startswith("priority ")
                            or stripped.startswith("police ")
                            or stripped.startswith("shape ")
                        ) and not in_class:
                            repaired_lines_pm.append(f" class {cm_name}")
                            line = "  " + stripped
                            in_class = True
                        elif not (
                            line.startswith(" ") or line.startswith("\t")
                        ) and not (
                            stripped.startswith("class ")
                            or stripped.startswith("set ")
                            or stripped.startswith("bandwidth ")
                            or stripped.startswith("priority ")
                            or stripped.startswith("police ")
                            or stripped.startswith("shape ")
                        ):
                            in_policy_map = False
                            in_class = False

                    repaired_lines_pm.append(line)
                processed = "\n".join(repaired_lines_pm)

        # 6. Fix common Cisco logging command hallucinations
        #    'logging buffer-size N'  ->  'logging buffered N'  (wrong keyword)
        #    'logging buffer N'       ->  'logging buffered N'  (abbreviated wrong form)
        processed = re.sub(
            r"\blogging\s+buffer(?:-size|)\s+(\d+)",
            r"logging buffered \1",
            processed,
            flags=re.IGNORECASE,
        )
        #    'logging buffer-size N <severity>'  ->  'logging buffered N <severity>'
        processed = re.sub(
            r"\blogging\s+buffer(?:-size|)\s+(\d+)\s+(\S+)",
            r"logging buffered \1 \2",
            processed,
            flags=re.IGNORECASE,
        )

        # 7. Fix common IKE/IPsec isakmp policy command hallucinations
        #    'encryption aes 256'  ->  'encr aes 256'  (wrong keyword; correct is 'encr')
        #    'encryption aes 128'  ->  'encr aes 128'
        #    'encryption 3des'     ->  'encr 3des'
        processed = re.sub(
            r"^\s*encryption\s+(aes(?:\s+\d+)?|3des|des)\s*$",
            lambda m: m.group(0).replace("encryption", "encr", 1),
            processed,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        #    'authentication pre-shared-key'  ->  'authentication pre-share'
        processed = re.sub(
            r"\bauthentication\s+pre-shared-key\b",
            "authentication pre-share",
            processed,
            flags=re.IGNORECASE,
        )
        #    'hash sha-256'  ->  'hash sha256'  (IOS uses no hyphen for sha variants)
        processed = re.sub(
            r"\bhash\s+sha-(\d+)\b",
            r"hash sha\1",
            processed,
            flags=re.IGNORECASE,
        )

        # 8. Normalize BGP dampening keyword syntax to positional IOS syntax:
        #    Cisco IOS requires all 4 positional parameters: <half-life> <reuse> <suppress> <max-suppress>
        #    'bgp dampening half-life 900 reuse 750 suppress 2000' -> 'bgp dampening 15 750 2000 60'
        def fix_bgp_dampening(match):
            hl = int(match.group(1))
            if hl > 45:
                hl = max(1, round(hl / 60))
            reuse = match.group(2)
            suppress = match.group(3)
            max_sup = match.group(4)
            if max_sup:
                max_s = int(max_sup)
                if max_s > 255:
                    max_s = max(1, round(max_s / 60))
            else:
                max_s = min(255, max(1, hl * 4))
            return f"bgp dampening {hl} {reuse} {suppress} {max_s}"

        processed = re.sub(
            r"\bbgp\s+dampening\s+(?:half-life\s+)?(\d+)\s+(?:reuse\s+)?(\d+)\s+(?:suppress\s+)?(\d+)(?:\s+(?:max-suppress(?:-time)?\s+)?(\d+))?",
            fix_bgp_dampening,
            processed,
            flags=re.IGNORECASE,
        )

        # 9. Normalize Cisco OSPF Fast-Reroute syntax:
        #    Under router: 'fast-reroute per-prefix ...' -> 'fast-reroute per-prefix enable prefix-priority low'
        #    Under interface: 'ip ospf fast-reroute per-prefix ...' -> 'ip ospf fast-reroute per-prefix candidate lfa'
        processed = re.sub(
            r"^\s*fast-reroute\s+per-prefix(?:\s+.*)?\s*$",
            "fast-reroute per-prefix enable prefix-priority low",
            processed,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        processed = re.sub(
            r"^\s*ip\s+ospf\s+fast-reroute\s+per-prefix(?:\s+protection)?\s*$",
            "ip ospf fast-reroute per-prefix candidate lfa",
            processed,
            flags=re.IGNORECASE | re.MULTILINE,
        )

        # Deduplicate consecutive identical lines
        dedup_lines = []
        for line in processed.splitlines():
            if not dedup_lines or line.strip() != dedup_lines[-1].strip() or not line.strip():
                dedup_lines.append(line)
        processed = "\n".join(dedup_lines)

        # 10. Normalize passive-interface Loopback 0 -> passive-interface Loopback0 (no space)
        processed = re.sub(
            r"\b(passive-interface\s+(?:Loopback|Ethernet|FastEthernet|GigabitEthernet))\s+(\d+)\b",
            r"\1\2",
            processed,
            flags=re.IGNORECASE,
        )

        # 11. Normalize Cisco GRE tunnel mode to include 'ip'
        processed = re.sub(
            r"^\s*tunnel\s+mode\s+gre\s*$",
            "tunnel mode gre ip",
            processed,
            flags=re.IGNORECASE | re.MULTILINE,
        )

        # 12. Normalize Cisco BFD interval to include required multiplier
        def fix_cisco_bfd(match):
            full = match.group(0)
            if "multiplier" not in full.lower():
                return f"{full.strip()} multiplier 3"
            return full

        processed = re.sub(
            r"\bbfd\s+interval\s+\d+\s+min_rx\s+\d+(?:\s+multiplier\s+\d+)?\b",
            fix_cisco_bfd,
            processed,
            flags=re.IGNORECASE,
        )

        # 13. Fix extra 0.0.0.0 in static default routes
        processed = re.sub(
            r"\bip\s+route\s+0\.0\.0\.0\s+0\.0\.0\.0\s+0\.0\.0\.0\s+",
            "ip route 0.0.0.0 0.0.0.0 ",
            processed,
            flags=re.IGNORECASE,
        )

        # 14. Fix misplaced interface OSPFv3 command under router ospf
        lines_v6 = processed.splitlines()
        repaired_v6 = []
        in_ipv6_rtr_ospf = False
        for line in lines_v6:
            stripped = line.strip()
            if stripped.startswith("ipv6 router ospf "):
                in_ipv6_rtr_ospf = True
                repaired_v6.append(line)
            elif in_ipv6_rtr_ospf:
                if stripped.startswith("ipv6 ospf ") and "area" in stripped:
                    # In Cisco IOS, 'ipv6 ospf <pid> area <aid>' is an interface command, not router config mode
                    continue
                elif stripped and not line.startswith((" ", "\t")):
                    in_ipv6_rtr_ospf = False
                    repaired_v6.append(line)
                else:
                    repaired_v6.append(line)
            else:
                repaired_v6.append(line)
        processed = "\n".join(repaired_v6)

        return processed


class JuniperNormalizer(BaseVendorNormalizer):
    """
    Juniper-specific configuration normalizer.
    """

    def normalize_ip_parameters(self, parameters: dict[str, Any]) -> str:
        hints = []
        for key, val in parameters.items():
            if not isinstance(val, str):
                continue

            ipv4_match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})/(\d+)", val)
            ipv6_match = re.search(r"([0-9a-fA-F:]+)/(\d+)", val)
            match = ipv4_match or ipv6_match

            if match:
                ip_base = match.group(1)
                prefix = match.group(2)
                try:
                    ipaddress.ip_address(ip_base)
                    hints.append(
                        f"For '{key}': Use CIDR notation {ip_base}/{prefix} directly."
                    )
                except Exception:
                    pass

        if not hints:
            hints.append("Defaults: Use 'ge-0/0/0' for interfaces if none specified.")

        return "\n### SYNTACTIC FORMATTING HINTS ###\n" + "\n".join(hints) + "\n"

    def post_process_config(self, config: str) -> str:
        # Fix extra 0.0.0.0 in static default routes
        config = re.sub(
            r"\bip\s+route\s+0\.0\.0\.0\s+0\.0\.0\.0\s+0\.0\.0\.0\s+",
            "ip route 0.0.0.0/0 ",
            config,
            flags=re.IGNORECASE,
        )
        return config


class VyOSNormalizer(BaseVendorNormalizer):
    """
    VyOS-specific configuration normalizer.
    """

    def normalize_ip_parameters(self, parameters: dict[str, Any]) -> str:
        hints = []
        for key, val in parameters.items():
            if not isinstance(val, str):
                continue

            ipv4_match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})/(\d+)", val)
            ipv6_match = re.search(r"([0-9a-fA-F:]+)/(\d+)", val)
            match = ipv4_match or ipv6_match

            if match:
                ip_base = match.group(1)
                prefix = match.group(2)
                try:
                    ipaddress.ip_address(ip_base)
                    hints.append(
                        f"For '{key}': Use CIDR notation {ip_base}/{prefix} directly."
                    )
                except Exception:
                    pass

        if not hints:
            hints.append(
                "Defaults: Use 'eth1' for interfaces if none specified (eth0 reserved for management)."
            )

        return "\n### SYNTACTIC FORMATTING HINTS ###\n" + "\n".join(hints) + "\n"

    def post_process_config(self, config: str) -> str:
        # Fix extra 0.0.0.0 in static default routes
        config = re.sub(
            r"\bip\s+route\s+0\.0\.0\.0\s+0\.0\.0\.0\s+0\.0\.0\.0\s+",
            "ip route 0.0.0.0/0 ",
            config,
            flags=re.IGNORECASE,
        )
        return config


class FRRNormalizer(BaseVendorNormalizer):
    """
    FRRouting-specific configuration normalizer.
    """

    def normalize_ip_parameters(self, parameters: dict[str, Any]) -> str:
        hints = []
        for key, val in parameters.items():
            if not isinstance(val, str):
                continue

            ipv4_match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})/(\d+)", val)
            ipv6_match = re.search(r"([0-9a-fA-F:]+)/(\d+)", val)
            match = ipv4_match or ipv6_match

            if match:
                ip_base = match.group(1)
                prefix = match.group(2)
                try:
                    ipaddress.ip_address(ip_base)
                    hints.append(
                        f"For '{key}': Use CIDR notation {ip_base}/{prefix} directly."
                    )
                except Exception:
                    pass

        if not hints:
            hints.append(
                "Defaults: Use 'eth0' or 'eth1' for interfaces."
            )

        return "\n### SYNTACTIC FORMATTING HINTS ###\n" + "\n".join(hints) + "\n"

    def post_process_config(self, config: str) -> str:
        # Fix extra 0.0.0.0 in static default routes
        config = re.sub(
            r"\bip\s+route\s+0\.0\.0\.0\s+0\.0\.0\.0\s+0\.0\.0\.0\s+",
            "ip route 0.0.0.0/0 ",
            config,
            flags=re.IGNORECASE,
        )
        return config


class ParameterNormalizer:
    """
    Utility class to normalize network parameters for specific vendors.
    Specifically handles IP address/mask to Cisco wildcard conversions.
    """

    @staticmethod
    def _get_normalizer(vendor: str | None) -> BaseVendorNormalizer:
        vendor_clean = (vendor or "cisco").lower().strip()
        if vendor_clean in ("frr", "linux"):
            return FRRNormalizer()
        elif vendor_clean == "juniper":
            return JuniperNormalizer()
        elif vendor_clean == "vyos":
            return VyOSNormalizer()
        else:
            return CiscoNormalizer()

    @staticmethod
    def normalize_ip_parameters(parameters: dict[str, Any], vendor: str | None) -> str:
        """
        Scans parameters for IP/CIDR strings and generates vendor-specific hints.
        """
        normalizer = ParameterNormalizer._get_normalizer(vendor)
        return normalizer.normalize_ip_parameters(parameters)

    @staticmethod
    def post_process_config(config: str, vendor: str | None) -> str:
        """
        Final pass to fix common syntactic errors that Batfish/GNS3 reject.
        Example: Converting CIDR to Mask for Cisco static routes.
        """
        normalizer = ParameterNormalizer._get_normalizer(vendor)
        return normalizer.post_process_config(config)
