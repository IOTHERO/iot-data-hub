// The web build (a preview in the browser) cannot use multicast or scan: nothing is found.

Future<Map<String, String>> discoverDevices(bool Function(String host) allowed) async => {};

Future<Map<String, String>> scanSubnet(Set<String> wanted, List<int> ports,
        bool Function(String host) allowed) async =>
    {};
