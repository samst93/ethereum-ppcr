# C6B7D9: revised isolation and reproducibility plan (pilot P1B)

- **Date:** 2026-12-12.
- **Status:** PLAN. Nothing in it has started.
  - Every step that changes a system or firewall setting, installs software, creates a virtual machine or uses
    substantial disk space needs the owner's approval first (section 9).
  - This document asks for none of them.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Follows:**
  - pilot P1 (`reports/c6b7d9-pilot-p1-nethermind/`, commit 6c435c0);
  - its review addendum (`ppcr_c6b7d9_p1_review_addendum.md`).
- **ConsensusReadiness:** NOT_ESTABLISHED.

## 1. Purpose and scope

P1 showed two things about Nethermind 2.3.0:

- **Its own options cannot keep it offline** (DEF-26).
- **Its disk use is not understood** (DEF-28).

ChatGPT asked for a revised plan that prefers a dedicated offline environment with independently established
network containment. It also asked that no full second-client replay (P2) start until three things are assessed:
isolation, resource feasibility, and the remaining methodological requirements.

**P1B does four things:**

1. Sets up a contained environment and shows that it is contained (sections 3 and 4).
2. Runs, inside it, the positive control C0 and controls N1 to N6 (section 5).
3. Measures the disk growth and the resources a full run would need, within fixed caps (section 6).
4. Sets the conditions P2 must meet before it can be proposed (section 7).

**P1B is not P2.** It runs no import beyond block 131,071, except one bounded resource segment that would be
named and approved separately (RF4).

## 2. What P1 taught, and what changes

| Lesson from P1 | Change in P1B |
|---|---|
| The client contacts an IP-lookup service despite its offline options (DEF-26) | Containment comes from the environment, not from the client (IC1) |
| The 4-second socket sampling missed a connection that lasted under a second | The fast network watcher runs in every run (IC4) |
| Attempt 2 was started without `DOTNET_BUNDLE_EXTRACT_BASE_DIR`, an operator error | The launcher sets the variable itself, or refuses to start (T2) |
| The preparation versions of two tools were not kept (DEF-27) | Every tool version is kept as a file before it is used (T1) |
| A restart with no import added 25 arena files of 1 GiB each (DEF-28) | Bounded measurements before any full run (section 6) |
| A finding with no owning process can be attributed only by time | Such attributions are recorded as circumstantial (T6) |
| Equal receipts cannot show that the node computed them | A new control, N6 (section 5) |

## 3. Containment requirements

From now on, "isolated" means all of IC1 to IC7.

| ID | Requirement |
|---|---|
| IC1 | **Containment is a property of the environment**, not of the client's options or of any program in the run |
| IC2 | **It is set up before the client or any data enter the environment.** The owner sets it up, or Claude does with the owner's approval, and records what was done |
| IC3 | **It is checked before and after every run, by tools other than the client.** The checks that send nothing: no network interface other than loopback is up; no default route for IPv4 or IPv6; no DNS server configured. For a virtual machine, the hypervisor's configuration also shows no network adapter. One optional active check: a TCP connection to a public address, with a 3-second timeout, must fail. It sends a packet only if containment is already broken, and the owner may leave it out |
| IC4 | **The fast network watcher runs in every run:** TCP tables every 0.25 seconds, UDP every second. The evaluator reads its records |
| IC5 | **Verdict rule.** Containment fails, and the pilot ends, if any check in IC3 passes when it should fail, or if any connection to a non-loopback address reaches ESTABLISHED. A connection attempt that fails inside a contained environment is recorded as a finding about the client, not as a containment failure: P1 already showed that the client tries to connect, and containment, not the client, is what P1B relies on. This rule is fixed before the first run and needs the owner's approval (section 9) |
| IC6 | **Files enter and leave only with SHA-256 manifests,** checked on both sides: the archives, the client, the tools and the crafted controls going in; the records coming out |
| IC7 | **Keys and personal data:** nothing enters that the run does not need. The node key, keystore and JWT secret stay inside and are not copied out |

A stronger form of IC2 and IC3, in which a person other than the owner checks the containment, would count
toward independent review. It is OUTSTANDING and not part of P1B.

## 4. The environment: options for the owner

| | E1: a dedicated offline computer | E2: a virtual machine with no network adapter | E3: this computer with its network adapters disabled | E4: this computer with an outbound firewall rule |
|---|---|---|---|---|
| What it is | A second computer with no network connection: cable unplugged, wireless off or absent | A Linux virtual machine on this computer, created with no network adapter | The owner disables every network adapter for the length of each run | A Windows Defender Firewall rule blocking outbound traffic for nethermind.exe |
| What contains it | Physical: no link | The hypervisor: no adapter exists | The operating system | The firewall, for one program only |
| Independent of the client | Yes | Yes | Yes | Yes |
| DNS contained | Yes | Yes | Yes | No. Windows sends DNS queries through its DNS Client service, not from the program, so a program rule would not stop the lookup's DNS query (REPORTED, Windows design) |
| A dedicated environment | Yes | Yes, inside this computer | No: the owner's everyday computer | No |
| Software to install | Python 3 if it is missing. The client and tools are copied in on a USB drive | A hypervisor (VirtualBox, because Windows 11 Home does not include Hyper-V, REPORTED), a Linux image, the client's linux-x64 build | None | None |
| Downloads (each named, with source and size, before approval) | None, if the P1 files are copied in | Hypervisor installer, Linux image, client linux-x64 zip | None | None |
| Tool changes | None: the P1 tools run on Windows | Linux versions of the launcher, the stopper and the watcher (the watcher would read `/proc/net/tcp`, `tcp6`, `udp`, `udp6`), each tested offline first | A containment gate in the sequencer: it waits for the IC3 checks to pass before each run | None |
| Who runs it | The owner runs one prepared command and copies the records back. Claude prepares and evaluates, but cannot reach an offline computer | Claude, from the host, through a channel that is not a network (the hypervisor's guest control or a shared folder), with the owner's approval | The owner, with a prepared script, because Claude cannot work while the computer is offline | Claude |
| Memory | That computer's own | Reserved for the VM: at least 4 GB for P1B. This computer has 15.7 GB, with 1.6 GB free when measured, so other programs would have to close | This computer's | This computer's |
| Disk (P1B, with the caps in section 6) | Up to 150 GB | Up to 150 GB, plus the VM's system disk | Up to 150 GB on D: (1.1 TB free) | The same |
| Effect on the owner | Needs a spare computer | A hypervisor installed on this computer | The computer is offline during each run | A firewall setting |
| Assessment | Strongest containment, and a computing environment separate from the geth runs, though still the owner's and so not independent under DEF-09 | Strong containment. A Linux guest also tests whether DEF-28 is Windows-specific: the client's help describes freeing arena space as Linux-only | Containment outside the client, but not a dedicated environment. A fallback for the short controls only | Does not meet the requirement. At most an extra layer |

**Recommendation.**

1. **E1, if the owner has a suitable spare computer.**
2. **Otherwise E2.**
3. **E3 only if neither is possible,** and only for the short controls.
4. **E4 should not be the only containment.**

The choice is the owner's.

**Independence.** None of the four options is an independent computing environment (DEF-09), because each is the
owner's.

## 5. The P1B runs

Each run imports into a new data folder and is stopped by the launcher after its checks, one node at a time, as
in P1.

| Run | Input | Purpose | Expected result |
|---|---|---|---|
| P1B-C0 | Genuine archive 0, no trusted accumulators | Positive control in the new environment | Head 8,191, main check PASS. Its output is the baseline the rejection controls are compared with |
| P1B-N1 | Archive 0 with block 8,191's state root altered and the genuine file's checksum line | Repeat of P1's N1, so that every control has a result in the same environment | Rejected by the checksum; head 0 |
| P1B-N2 | The same altered archive with a matching checksum line, imported with the trusted accumulators | As planned for P1 | Rejected because its accumulator is not trusted; head 0 |
| P1B-N3 | Archive 0 with one nonce bit of block 8,191 flipped, the file made consistent | As planned for P1 | Determinate either way, and recorded: head 8,191 means the era import does not check seals, head 8,190 means it does |
| P1B-N4 | Archive 0 with block 8,191's state root altered, the file made consistent | As planned for P1 | Block 8,191 rejected after it is executed; head 8,190 |
| P1B-N5 | Genuine archive 0 with the NC5 chain specification: Homestead moved to block 1 (P1's revision 1) | As planned for P1 | Block 1 rejected for its difficulty; head 0 |
| P1B-N6 (new) | Archive 5 with one receipt of block 46,147 altered (its cumulative gas), with a matching checksum line, imported after genuine archives 0 to 4 | Receipt computation (K3) | Any of three outcomes, each informative (below) |

**How N6's outcomes are read.**

| Outcome | What it would show |
|---|---|
| The import rejects archive 5 | The era import checks the archive's receipts against the header's receipts root |
| The import accepts it, and the node returns the genuine receipt | The node computed the receipt itself |
| The import accepts it, and the node returns the altered receipt | The node stores the archive's receipts without checking them |

**Inputs for the controls.**

- N1 to N5 reuse P1's crafted archives, after their SHA-256 are re-checked against P1's craft record.
- N6's archive is made offline before any run, with the P1 craft tool extended and tested, as P1's controls were.

**Caps.**

- At most 12 runs: C0, N1 to N6, three restarts for RF1, and an import and a restart for RF2.
- At most 9 query-only follow-ups.
- Each run is capped at one hour.

**The positive runs are not repeated.** P1's R1 to R4 stay as scoped evidence. P2 would cover the same blocks
again with the same checks.

## 6. Resource feasibility

| ID | Measurement | Cap |
|---|---|---|
| RF1 | After P1B-C0's import, three restarts with no import. Record the data folder's size, and the arena files' number and sizes, after each. In E2 this runs under Linux, where the client's help says freed arena space is returned to the disk, and is compared with P1's R4 under Windows | Stop when the data folder passes 60 GB |
| RF2 | A second import of archive 0 with `--FlatDb.ArenaFileSizeBytes 67108864` (64 MiB), then one restart. If the growth shrinks with the file size, the files are reserved space; if not, they hold data | The same cap |
| RF3 | Every P1B data folder together | Stop when the total passes 150 GB |
| RF4 | A bounded import segment beyond block 131,071, to measure memory, disk and time per block where blocks carry more transactions. Its range, disk cap and duration are named and approved separately, after RF1 to RF3 | Named before approval |

**What is known about the cost of a full run.**

- **Time:** C5I's geth import of blocks 131,072 to 4,501,968 took 42.47 hours of import time (REPORTED, part 1,
  claim C4).
- **Rates from P1:** Nethermind imported 47.9, 45.3 and 32.1 blocks per second over blocks 1 to 131,071. Those
  blocks carry few transactions, so the rates do not extrapolate.
- **Disk:** part 1's estimate of up to 400 GB for P2 assumed geth's archive mode. For Nethermind it is not
  supported until DEF-28 is settled.
- **Memory:** P1's peak working set was 1.30 GB; geth's peak in C5I was 5.44 GB. Part 1's assumption A4, that
  the 2017 state fits within this computer's memory, is still an ASSUMPTION. Only 1.6 GB was free when measured.

## 7. The gate for the full run P2

P2 may be proposed, as its own plan, only when all of these hold:

| ID | Condition |
|---|---|
| G1 | **Containment:** the environment met IC1 to IC7 throughout P1B |
| G2 | **Controls:** C0 and N1 to N6 each have a determinate, recorded result. What Nethermind's era import checks block by block is then classified from them |
| G3 | **Resources:** DEF-28 explained or bounded, and estimates of disk, memory and time with stated margins (RF1 to RF4). The owner approves the disk, time and computer use |
| G4 | **Tool provenance:** every tool version P1B used is kept and pinned. DEF-27 does not recur |
| G5 | **Comparison scope, fixed in advance:** CF4 to CF9, with denser checkpoints than P1. These include C5I's 539 checkpoints, the DAO fork at block 1,920,000 (how the client applies it: CF10 behaviour), the snapshot at block 4,501,968 (CF8) and block 4,501,969 (CF9) |
| G6 | **Review:** ChatGPT's challenge of P1B's results, recorded |
| G7 | **Approval:** the owner approves P2's computation, disk use and duration |

## 8. Tool and record rules

| ID | Rule |
|---|---|
| T1 | Every tool file is copied into a versioned folder and pinned before its first use. A change makes a new version beside the old one, never an overwrite |
| T2 | The launcher sets `DOTNET_BUNDLE_EXTRACT_BASE_DIR` to the pilot's folder itself, or refuses to start if it cannot. This is tested offline before any run (Windows options only) |
| T3 | Acceptance criteria are fixed in the evaluator before the first run. Any change is a written revision, made before the runs it affects |
| T4 | Raw records stay in the environment's data folder. Copies leave through the collect tool, which replaces personal data and records the raw files' SHA-256 |
| T5 | Exit codes, failed attempts and stops are kept, as in P1 |
| T6 | A watcher finding with no owning process is attributed by time window as circumstantial evidence, and labelled that way in the evaluation |

## 9. Approvals P1B would need

None is requested by this document. Each is the owner's decision, made when the owner chooses an environment.

| Option | Approvals |
|---|---|
| All options | The choice of environment; the IC5 verdict rule; up to 12 runs and 9 query-only follow-ups; disk use up to the caps in section 6 (150 GB in all); RF4's segment, separately |
| E1 | Use of the spare computer; copying the inputs and records by USB drive; Python on that computer, if it is missing |
| E2 | Installing the hypervisor; downloading a Linux image and the client's linux-x64 zip (each named with its source and size first); creating the VM with no network adapter, and its memory and disk; the host-to-guest channel |
| E3 | Disabling the network adapters for each run. The owner does this |
| E4 | A firewall rule. The owner makes it. Not recommended as the only containment |

## 10. What does not change

- P1's records, verdicts and published folder stay as they are. P1B is a new pilot with its own records.
- DEF-05, DEF-26, DEF-27 and DEF-28 stay OUTSTANDING until their closing criteria are met.
- **Hard limits:**
  - no live network actions or transactions;
  - no authorization bypass;
  - the library storage policy stays unresolved;
  - ConsensusReadiness stays NOT_ESTABLISHED.
