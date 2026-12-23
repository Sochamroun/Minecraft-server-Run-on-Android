# Platform and Version Compatibility

This repository does not currently record a tested Android, Termux, Java, and
Minecraft/server-version combination. The broad version ranges previously shown
in the README were not backed by reproducible test evidence and have been
removed.

| Android / CPU architecture | Termux version | Java runtime | Minecraft version | Server | Status / evidence |
|---|---|---|---|---|---|
| Not recorded | Not recorded | Not recorded | Not recorded | Vanilla, Paper, Leaf | Not verified in this repository |

The local automated suite checks Python behavior, shell syntax, and input
validation. It does not establish that a server starts successfully on an
Android device.

Minecraft server releases can require different Java versions. Check the
release notes for the selected Minecraft release and the server project's
requirements before installing. This project has not verified a per-version
Java mapping, so it does not claim that Java 21 or Java 25 works across the
listed server history.

When a combination is tested, record the device architecture, Android and
Termux versions, Java version, Minecraft/server release, and the test result
here. Keep untested combinations labelled as untested.
