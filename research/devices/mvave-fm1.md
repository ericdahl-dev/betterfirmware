# mVave FM-1

**Type:** Small FM/synth pedal-format device with an open firmware platform.
**Reflash target:** **Yes.** This is the model case for the project.

## Why it is open

The FM-1 has an open firmware ecosystem. There is a community loader/runtime
(`fm1-dock`) and a listing site (The Firmware Hub, thefirmwarehub.com) where
custom firmwares are published with their source. Firmwares use an `FM-1_9NN`
identity convention so web installers can resume a cut-off install, and families
of IDs are claimed per project.

## Work done here

An original JX-8P-style synth firmware (**FM1-8P**) was built for it: a from-scratch
synth voice/engine running as a module on the fm1-dock host runtime, with an
on-device UI modeled on the original JX-8P workflow. This is genuine "better
firmware": new capability the stock device never had.

## Takeaway for the project

The FM-1 is, so far, the only device in the survey where replacing the firmware
is the right path. It is open by design. Everything else in the survey is better
improved from the outside.
