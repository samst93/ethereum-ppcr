// Command ppcr_c6b7d8_history_check verifies the pre-merge Ethereum header chain stored in
// era1 archives, for PPCR stage C6B7D8 (Historical Consensus Assurance).
//
// For every archive it checks the SHA-256 pin, the e2store and era1 structure, the block
// index and the stored accumulator root. For every block it recomputes the block hash,
// checks the parent link, the total-difficulty record and the uncle hash, and verifies the
// header and its uncles against go-ethereum v1.10.26's Ethash consensus rules, proof of
// work included. Build it against go-ethereum v1.10.26, a release that still verifies
// Ethash.
//
// Usage:
//
//	ppcr_c6b7d8_history_check -era1 DIR -pins nimbus-frozen.json -out DIR [-from 0] [-to 549] [-workers N]
//
// Exit status: 0 when every check passes, 1 when any check fails, 2 on a usage or I/O error.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/csv"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"math/big"
	"os"
	"path/filepath"
	"runtime"
	"runtime/debug"
	"strconv"
	"sync"
	"sync/atomic"
	"time"

	"github.com/ethereum/go-ethereum/common"
	"github.com/ethereum/go-ethereum/consensus/ethash"
	"github.com/ethereum/go-ethereum/core/types"
	"github.com/ethereum/go-ethereum/params"
	"github.com/ethereum/go-ethereum/rlp"
	"github.com/golang/snappy"
	"golang.org/x/crypto/sha3"
)

const (
	typeVersion     = 0x3265
	typeHeader      = 0x03
	typeBody        = 0x04
	typeReceipts    = 0x05
	typeTD          = 0x06
	typeAccumulator = 0x07
	typeBlockIndex  = 0x3266

	epochSize   = 8192
	tailKeep    = 16  // blocks of the previous epoch kept for parent and uncle lookups
	ancestryGap = 8   // blocks after a mid-chain range start whose uncles cannot be checked
	maxFailures = 200 // failures listed in the result; all are counted

	resultName = "ppcr_c6b7d8_history_result.json"
	epochsName = "ppcr_c6b7d8_epochs.csv"
	rootsName  = "ppcr_c6b7d8_epoch_roots.txt"
)

var (
	genesisHash       = common.HexToHash("0xd4e56740f876aef8c010b86a40d5f56745a118d0906a34e69aec8c0db1cb8fa3")
	genesisDifficulty = big.NewInt(17179869184)
	knownHashes       = map[uint64]common.Hash{
		0:       genesisHash,
		4501967: common.HexToHash("0xfacdade369713e281a6a210d29c344ff81a44fc61068bf051eacdf21752b4884"),
		4501968: common.HexToHash("0xfa31f3dc57eddd5e481406b66b92d0968a6cec8f27bb459db9b8e97a5731ac91"),
		4501969: common.HexToHash("0x894f3aac1c8a0c9b05d2cbe6c0c9af907ca44a1c96aeda69a0ec064b9a74b790"),
	}
	snapshotNumber    = uint64(4501968)
	snapshotStateRoot = common.HexToHash("0xb1f01f4c02cf90ffb4011de01da52c6681255654c8767f5b999c65fe1a61a53b")
)

// blk is a decoded block: its header, uncles and total difficulty.
type blk struct {
	number uint64
	hash   common.Hash
	header *types.Header
	uncles []*types.Header
	td     *big.Int
}

// chain serves headers and blocks from a window of decoded blocks to the ethash engine.
type chain struct {
	byNum  map[uint64]*blk
	byHash map[common.Hash]*blk
	head   *types.Header
}

func (c *chain) Config() *params.ChainConfig  { return params.MainnetChainConfig }
func (c *chain) CurrentHeader() *types.Header { return c.head }

func (c *chain) GetHeader(hash common.Hash, number uint64) *types.Header {
	if b := c.byNum[number]; b != nil && b.hash == hash {
		return b.header
	}
	return nil
}

func (c *chain) GetHeaderByNumber(number uint64) *types.Header {
	if b := c.byNum[number]; b != nil {
		return b.header
	}
	return nil
}

func (c *chain) GetHeaderByHash(hash common.Hash) *types.Header {
	if b := c.byHash[hash]; b != nil {
		return b.header
	}
	return nil
}

func (c *chain) GetTd(hash common.Hash, number uint64) *big.Int {
	if b := c.byNum[number]; b != nil && b.hash == hash {
		return new(big.Int).Set(b.td)
	}
	return nil
}

func (c *chain) GetBlock(hash common.Hash, number uint64) *types.Block {
	if b := c.byNum[number]; b != nil && b.hash == hash {
		return types.NewBlockWithHeader(b.header).WithBody(nil, b.uncles)
	}
	return nil
}

type failure struct {
	Epoch  int    `json:"epoch"`
	Block  int64  `json:"block"` // -1 when the failure concerns the whole archive
	Check  string `json:"check"`
	Detail string `json:"detail"`
}

type tracker struct {
	mu    sync.Mutex
	count int
	list  []failure
}

func (t *tracker) add(epoch int, block int64, check, detail string) {
	t.mu.Lock()
	defer t.mu.Unlock()
	t.count++
	if len(t.list) < maxFailures {
		t.list = append(t.list, failure{epoch, block, check, detail})
	}
}

func (t *tracker) n() int {
	t.mu.Lock()
	defer t.mu.Unlock()
	return t.count
}

// e2store entries: type (uint16 LE), length (uint32 LE), two reserved zero bytes, data.
type entry struct {
	typ  uint16
	off  int
	data []byte
}

func readEntry(buf []byte, off int) (entry, int, error) {
	if off+8 > len(buf) {
		return entry{}, 0, fmt.Errorf("truncated entry header at %d", off)
	}
	typ := binary.LittleEndian.Uint16(buf[off:])
	n := int(binary.LittleEndian.Uint32(buf[off+2:]))
	if buf[off+6] != 0 || buf[off+7] != 0 {
		return entry{}, 0, fmt.Errorf("nonzero reserved bytes at %d", off)
	}
	if off+8+n > len(buf) {
		return entry{}, 0, fmt.Errorf("truncated entry at %d", off)
	}
	return entry{typ, off, buf[off+8 : off+8+n]}, off + 8 + n, nil
}

func expect(buf []byte, off int, typ uint16) (entry, int, error) {
	e, next, err := readEntry(buf, off)
	if err != nil {
		return e, next, err
	}
	if e.typ != typ {
		return e, next, fmt.Errorf("entry at %d has type %#04x, expected %#04x", off, e.typ, typ)
	}
	return e, next, nil
}

func unsnappy(b []byte) ([]byte, error) {
	return io.ReadAll(snappy.NewReader(bytes.NewReader(b)))
}

type rawBlock struct {
	headerOff int
	header    []byte
	body      []byte
	td        []byte
}

type archive struct {
	blocks   []rawBlock
	acc      []byte
	indexOff int
	index    []byte
}

// parseEra1 reads: Version | (Header | Body | Receipts | TotalDifficulty)* | Accumulator | BlockIndex.
func parseEra1(buf []byte) (*archive, error) {
	v, off, err := expect(buf, 0, typeVersion)
	if err != nil {
		return nil, err
	}
	if len(v.data) != 0 {
		return nil, errors.New("version entry is not empty")
	}
	a := &archive{}
	for {
		e, next, err := readEntry(buf, off)
		if err != nil {
			return nil, err
		}
		switch e.typ {
		case typeHeader:
			rb := rawBlock{headerOff: e.off}
			if rb.header, err = unsnappy(e.data); err != nil {
				return nil, fmt.Errorf("header at %d: %v", e.off, err)
			}
			b, n, err := expect(buf, next, typeBody)
			if err != nil {
				return nil, err
			}
			if rb.body, err = unsnappy(b.data); err != nil {
				return nil, fmt.Errorf("body at %d: %v", b.off, err)
			}
			if _, n, err = expect(buf, n, typeReceipts); err != nil {
				return nil, err
			}
			t, n, err := expect(buf, n, typeTD)
			if err != nil {
				return nil, err
			}
			if len(t.data) != 32 {
				return nil, fmt.Errorf("total difficulty at %d has %d bytes", t.off, len(t.data))
			}
			rb.td = t.data
			a.blocks = append(a.blocks, rb)
			off = n
		case typeAccumulator:
			if len(e.data) != 32 {
				return nil, fmt.Errorf("accumulator root has %d bytes", len(e.data))
			}
			a.acc = e.data
			ix, n, err := expect(buf, next, typeBlockIndex)
			if err != nil {
				return nil, err
			}
			if n != len(buf) {
				return nil, fmt.Errorf("%d bytes follow the block index", len(buf)-n)
			}
			a.indexOff, a.index = ix.off, ix.data
			return a, nil
		default:
			return nil, fmt.Errorf("unexpected entry type %#04x at %d", e.typ, e.off)
		}
	}
}

// checkIndex checks the block index (start | offsets | count) and returns which offset
// convention locates every block's header entry.
func checkIndex(a *archive, start uint64) (string, error) {
	n := len(a.blocks)
	if len(a.index) != 16+8*n {
		return "", fmt.Errorf("index has %d bytes for %d blocks", len(a.index), n)
	}
	if s := binary.LittleEndian.Uint64(a.index); s != start {
		return "", fmt.Errorf("index starts at block %d, expected %d", s, start)
	}
	if c := binary.LittleEndian.Uint64(a.index[8+8*n:]); c != uint64(n) {
		return "", fmt.Errorf("index count %d, expected %d", c, n)
	}
	conventions := []struct {
		name string
		base func(i int) int64
	}{
		{"relative to the index entry", func(int) int64 { return int64(a.indexOff) }},
		{"relative to the index data", func(int) int64 { return int64(a.indexOff + 8) }},
		{"relative to each offset field", func(i int) int64 { return int64(a.indexOff + 16 + 8*i) }},
		{"absolute", func(int) int64 { return 0 }},
	}
	for _, c := range conventions {
		ok := true
		for i := 0; i < n && ok; i++ {
			rel := int64(binary.LittleEndian.Uint64(a.index[8+8*i:]))
			ok = c.base(i)+rel == int64(a.blocks[i].headerOff)
		}
		if ok {
			return c.name, nil
		}
	}
	return "", errors.New("block offsets match no known convention")
}

// bodyUncles returns the uncles and the transaction count of a pre-Shanghai block body.
func bodyUncles(raw []byte) ([]*types.Header, int, error) {
	content, rest, err := rlp.SplitList(raw)
	if err != nil {
		return nil, 0, err
	}
	if len(rest) != 0 {
		return nil, 0, errors.New("trailing bytes after the body")
	}
	kind, txs, afterTxs, err := rlp.Split(content)
	if err != nil {
		return nil, 0, err
	}
	if kind != rlp.List {
		return nil, 0, errors.New("transactions are not a list")
	}
	txCount, err := rlp.CountValues(txs)
	if err != nil {
		return nil, 0, err
	}
	kind, _, afterUncles, err := rlp.Split(afterTxs)
	if err != nil {
		return nil, 0, err
	}
	if kind != rlp.List {
		return nil, 0, errors.New("uncles are not a list")
	}
	if len(afterUncles) != 0 {
		return nil, 0, errors.New("body has more than two fields")
	}
	var uncles []*types.Header
	if err := rlp.DecodeBytes(afterTxs, &uncles); err != nil {
		return nil, 0, err
	}
	return uncles, txCount, nil
}

func keccak(b []byte) (h common.Hash) {
	d := sha3.NewLegacyKeccak256()
	d.Write(b)
	d.Sum(h[:0])
	return h
}

func fromLE(b []byte) *big.Int {
	be := make([]byte, len(b))
	for i := range b {
		be[len(b)-1-i] = b[i]
	}
	return new(big.Int).SetBytes(be)
}

func le32(x *big.Int) (out [32]byte) {
	x.FillBytes(out[:])
	for i, j := 0, 31; i < j; i, j = i+1, j-1 {
		out[i], out[j] = out[j], out[i]
	}
	return out
}

// accumulatorRoot is hash_tree_root(List[HeaderRecord(block_hash, total_difficulty), 8192]).
func accumulatorRoot(hashes []common.Hash, tds []*big.Int) common.Hash {
	nodes := make([][32]byte, epochSize)
	var buf [64]byte
	for i := range hashes {
		td := le32(tds[i])
		copy(buf[:32], hashes[i][:])
		copy(buf[32:], td[:])
		nodes[i] = sha256.Sum256(buf[:])
	}
	for len(nodes) > 1 {
		next := make([][32]byte, len(nodes)/2)
		for i := range next {
			copy(buf[:32], nodes[2*i][:])
			copy(buf[32:], nodes[2*i+1][:])
			next[i] = sha256.Sum256(buf[:])
		}
		nodes = next
	}
	copy(buf[:32], nodes[0][:])
	for i := 32; i < 64; i++ {
		buf[i] = 0
	}
	binary.LittleEndian.PutUint64(buf[32:], uint64(len(hashes)))
	return common.Hash(sha256.Sum256(buf[:]))
}

type pin struct {
	short string
	size  int64
	sha   string
}

type epochRow struct {
	epoch                                  int
	file, sha, stored, computed, indexConv string
	bytes                                  int64
	pinOK, rootOK, nameOK                  bool
	first, last                            uint64
	blocks                                 int
	txs                                    int64
	lastHash, lastTD                       string
	headersOK, uncles, unclesOK            int
	failures                               int
	seconds                                float64
}

func (r epochRow) record() []string {
	return []string{
		strconv.Itoa(r.epoch), r.file, strconv.FormatInt(r.bytes, 10), r.sha, strconv.FormatBool(r.pinOK),
		strconv.FormatUint(r.first, 10), strconv.FormatUint(r.last, 10), strconv.Itoa(r.blocks),
		strconv.FormatInt(r.txs, 10), r.stored, r.computed, strconv.FormatBool(r.rootOK),
		strconv.FormatBool(r.nameOK), r.indexConv, r.lastHash, r.lastTD, strconv.Itoa(r.headersOK),
		strconv.Itoa(r.uncles), strconv.Itoa(r.unclesOK), strconv.Itoa(r.failures),
		strconv.FormatFloat(r.seconds, 'f', 1, 64),
	}
}

func toolInfo() map[string]interface{} {
	info := map[string]interface{}{
		"go":         runtime.Version(),
		"goEthereum": params.VersionWithMeta,
		"platform":   runtime.GOOS + "/" + runtime.GOARCH,
	}
	if exe, err := os.Executable(); err == nil {
		if b, err := os.ReadFile(exe); err == nil {
			s := sha256.Sum256(b)
			info["executable"] = filepath.Base(exe)
			info["executableSha256"] = hex.EncodeToString(s[:])
		}
	}
	if bi, ok := debug.ReadBuildInfo(); ok {
		var deps []string
		for _, d := range bi.Deps {
			v := d.Path + "@" + d.Version
			if d.Replace != nil {
				v += " => " + d.Replace.Path
				if d.Replace.Version != "" {
					v += "@" + d.Replace.Version
				}
			}
			deps = append(deps, v)
		}
		info["modules"] = deps
	}
	return info
}

func main() {
	os.Exit(run())
}

func run() int {
	era1Dir := flag.String("era1", "", "directory holding mainnet-NNNNN-*.era1 archives")
	pinsPath := flag.String("pins", "", "nimbus-frozen.json: [short hash, bytes, SHA-256] per epoch")
	outDir := flag.String("out", "", "output directory")
	from := flag.Int("from", 0, "first epoch")
	to := flag.Int("to", 549, "last epoch")
	workers := flag.Int("workers", runtime.NumCPU(), "parallel verification threads")
	tamper := flag.Int64("tamper-nonce", -1, "negative control: flip one bit of this block's nonce before verification")
	flag.Parse()
	if *era1Dir == "" || *pinsPath == "" || *outDir == "" || *from < 0 || *to < *from || *workers < 1 {
		flag.Usage()
		return 2
	}
	runtime.GOMAXPROCS(*workers)
	for _, n := range []string{resultName, epochsName, rootsName} {
		if _, err := os.Stat(filepath.Join(*outDir, n)); err == nil {
			fmt.Fprintln(os.Stderr, "refusing to overwrite", n)
			return 2
		}
	}
	if err := os.MkdirAll(*outDir, 0o755); err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 2
	}

	pinsRaw, err := os.ReadFile(*pinsPath)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 2
	}
	var doc struct {
		Pins [][3]json.RawMessage `json:"pins"`
	}
	if err := json.Unmarshal(pinsRaw, &doc); err != nil {
		fmt.Fprintln(os.Stderr, "pins:", err)
		return 2
	}
	pins := make([]pin, len(doc.Pins))
	for i, p := range doc.Pins {
		if json.Unmarshal(p[0], &pins[i].short) != nil || json.Unmarshal(p[1], &pins[i].size) != nil ||
			json.Unmarshal(p[2], &pins[i].sha) != nil {
			fmt.Fprintln(os.Stderr, "malformed pin", i)
			return 2
		}
	}
	if len(pins) <= *to {
		fmt.Fprintf(os.Stderr, "pins cover %d epochs, need %d\n", len(pins), *to+1)
		return 2
	}
	paths := make(map[int]string)
	for ep := *from; ep <= *to; ep++ {
		m, _ := filepath.Glob(filepath.Join(*era1Dir, fmt.Sprintf("mainnet-%05d-*.era1", ep)))
		if len(m) != 1 {
			fmt.Fprintf(os.Stderr, "epoch %d: %d matching archives\n", ep, len(m))
			return 2
		}
		paths[ep] = m[0]
	}

	csvFile, err := os.OpenFile(filepath.Join(*outDir, epochsName), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o644)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 2
	}
	defer csvFile.Close()
	rootsFile, err := os.OpenFile(filepath.Join(*outDir, rootsName), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o644)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 2
	}
	defer rootsFile.Close()
	cw := csv.NewWriter(csvFile)
	cw.Write([]string{"epoch", "file", "bytes", "sha256", "pinMatch", "firstBlock", "lastBlock", "blocks",
		"transactions", "storedAccumulatorRoot", "computedAccumulatorRoot", "accumulatorMatch", "fileNameMatch",
		"blockIndex", "lastBlockHash", "lastTotalDifficulty", "headersVerified", "uncles", "unclesVerified",
		"failures", "seconds"})
	cw.Flush()

	engine := ethash.New(ethash.Config{CachesInMem: 3, DatasetsInMem: 1, PowMode: ethash.ModeNormal}, nil, false)
	defer engine.Close()

	var (
		fails      tracker
		tail       []*blk
		prev       *blk
		rangeStart = true
		lastBlock  uint64
		known      []map[string]interface{}
		snapshot   map[string]interface{}
		totals     = map[string]int64{}
		started    = time.Now().UTC()
	)
	totals["archives"] = int64(*to - *from + 1)
	for ep := *from; ep <= *to; ep++ {
		t0 := time.Now()
		before := fails.n()
		path := paths[ep]
		name := filepath.Base(path)
		buf, err := os.ReadFile(path)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			return 2
		}
		sum := sha256.Sum256(buf)
		row := epochRow{epoch: ep, file: name, bytes: int64(len(buf)), sha: hex.EncodeToString(sum[:])}
		short := name[len("mainnet-00000-") : len(name)-len(".era1")]
		row.pinOK = short == pins[ep].short && row.bytes == pins[ep].size && row.sha == pins[ep].sha
		if row.pinOK {
			totals["archivesMatchingPins"]++
		} else {
			fails.add(ep, -1, "archive pin", fmt.Sprintf("name %s, %d bytes, sha256 %s", short, row.bytes, row.sha))
		}
		finish := func() {
			row.failures = fails.n() - before
			row.seconds = time.Since(t0).Seconds()
			cw.Write(row.record())
			cw.Flush()
			fmt.Printf("epoch %05d blocks %d-%d pin %t root %t headers %d uncles %d/%d failures %d %.1fs\n",
				ep, row.first, row.last, row.pinOK, row.rootOK, row.headersOK, row.unclesOK, row.uncles,
				row.failures, row.seconds)
		}
		arc, err := parseEra1(buf)
		buf = nil
		if err != nil {
			fails.add(ep, -1, "era1 structure", err.Error())
			tail, prev, rangeStart = nil, nil, true
			finish()
			continue
		}
		start := uint64(ep) * epochSize
		if row.indexConv, err = checkIndex(arc, start); err != nil {
			fails.add(ep, -1, "block index", err.Error())
		} else {
			totals["blockIndexesValid"]++
		}

		blocks := make([]*blk, 0, len(arc.blocks))
		hashes := make([]common.Hash, 0, len(arc.blocks))
		tds := make([]*big.Int, 0, len(arc.blocks))
		broken := false
		for i, rb := range arc.blocks {
			n := start + uint64(i)
			h := new(types.Header)
			if err := rlp.DecodeBytes(rb.header, h); err != nil {
				fails.add(ep, int64(n), "header decoding", err.Error())
				broken = true
				break
			}
			if h.Number == nil || !h.Number.IsUint64() || h.Number.Uint64() != n {
				fails.add(ep, int64(n), "block number", fmt.Sprintf("header says %v", h.Number))
				broken = true
				break
			}
			hash := keccak(rb.header)
			if h.Hash() != hash {
				fails.add(ep, int64(n), "header re-encoding", h.Hash().Hex())
			}
			if int64(n) == *tamper {
				h.Nonce[7] ^= 1
				hash = h.Hash()
			}
			uncles, ntx, err := bodyUncles(rb.body)
			if err != nil {
				fails.add(ep, int64(n), "body decoding", err.Error())
				broken = true
				break
			}
			row.txs += int64(ntx)
			row.uncles += len(uncles)
			if types.CalcUncleHash(uncles) != h.UncleHash {
				fails.add(ep, int64(n), "uncle hash", "the body's uncles do not match the header")
			}
			td := fromLE(rb.td)
			b := &blk{number: n, hash: hash, header: h, uncles: uncles, td: td}
			switch {
			case n == 0:
				if hash != genesisHash {
					fails.add(ep, 0, "genesis hash", hash.Hex())
				}
				if h.Difficulty.Cmp(genesisDifficulty) != 0 || td.Cmp(genesisDifficulty) != 0 {
					fails.add(ep, 0, "genesis difficulty", h.Difficulty.String()+" / "+td.String())
				}
			case prev != nil:
				if h.ParentHash != prev.hash {
					fails.add(ep, int64(n), "parent link", h.ParentHash.Hex())
				}
				want := new(big.Int).Add(prev.td, h.Difficulty)
				if td.Cmp(want) != 0 {
					fails.add(ep, int64(n), "total difficulty", "record "+td.String()+", parent plus difficulty "+want.String())
				}
			}
			if want, ok := knownHashes[n]; ok {
				known = append(known, map[string]interface{}{"block": n, "expected": want.Hex(), "actual": hash.Hex(), "match": want == hash})
				if want != hash {
					fails.add(ep, int64(n), "known block hash", hash.Hex())
				}
			}
			if n == snapshotNumber {
				snapshot = map[string]interface{}{"block": n, "hash": hash.Hex(), "stateRoot": h.Root.Hex(),
					"stateRootMatches": h.Root == snapshotStateRoot, "totalDifficulty": td.String()}
				if h.Root != snapshotStateRoot {
					fails.add(ep, int64(n), "snapshot state root", h.Root.Hex())
				}
			}
			blocks = append(blocks, b)
			hashes = append(hashes, hash)
			tds = append(tds, td)
			prev = b
		}
		if broken || len(blocks) == 0 {
			tail, prev, rangeStart = nil, nil, true
			finish()
			continue
		}
		row.blocks = len(blocks)
		row.first, row.last = blocks[0].number, blocks[len(blocks)-1].number
		totals["blocks"] += int64(len(blocks))
		totals["transactions"] += row.txs
		totals["uncles"] += int64(row.uncles)
		if len(blocks) != epochSize {
			fails.add(ep, -1, "block count", strconv.Itoa(len(blocks)))
		}
		computed := accumulatorRoot(hashes, tds)
		stored := common.BytesToHash(arc.acc)
		row.stored, row.computed = stored.Hex(), computed.Hex()
		row.rootOK = computed == stored
		row.nameOK = short == hex.EncodeToString(computed[:4])
		if row.rootOK {
			totals["accumulatorRootsMatching"]++
		} else {
			fails.add(ep, -1, "accumulator root", "stored "+stored.Hex()+", computed "+computed.Hex())
		}
		if row.nameOK {
			totals["fileNamesMatching"]++
		} else {
			fails.add(ep, -1, "file name", "name "+short+", computed root "+computed.Hex())
		}
		fmt.Fprintf(rootsFile, "%05d %s\n", ep, computed.Hex())
		last := blocks[len(blocks)-1]
		row.lastHash, row.lastTD = last.hash.Hex(), last.td.String()
		lastBlock = last.number

		cr := &chain{byNum: make(map[uint64]*blk, len(tail)+len(blocks)),
			byHash: make(map[common.Hash]*blk, len(tail)+len(blocks)), head: last.header}
		for _, b := range tail {
			cr.byNum[b.number], cr.byHash[b.hash] = b, b
		}
		for _, b := range blocks {
			cr.byNum[b.number], cr.byHash[b.hash] = b, b
		}

		// Headers: Ethash consensus rules, proof of work included. The first block of a
		// range (genesis, or a block whose parent was not read) has no parent to check against.
		first := 0
		if rangeStart {
			first = 1
		}
		hs := make([]*types.Header, 0, len(blocks))
		for _, b := range blocks[first:] {
			hs = append(hs, b.header)
		}
		if len(hs) > 0 {
			seals := make([]bool, len(hs))
			for i := range seals {
				seals[i] = true
			}
			abort, results := engine.VerifyHeaders(cr, hs, seals)
			for i := range hs {
				if err := <-results; err != nil {
					fails.add(ep, hs[i].Number.Int64(), "header consensus rules and proof of work", err.Error())
				} else {
					row.headersOK++
				}
			}
			close(abort)
		}
		totals["headersVerified"] += int64(row.headersOK)

		// Uncles: the same rules and proof of work, plus ancestry and duplicate checks.
		var jobs []*blk
		for i, b := range blocks {
			if len(b.uncles) == 0 {
				continue
			}
			if rangeStart && start != 0 && i < ancestryGap {
				totals["unclesSkippedAtRangeStart"] += int64(len(b.uncles))
				continue
			}
			jobs = append(jobs, b)
		}
		var unclesOK int64
		if len(jobs) > 0 {
			queue := make(chan *blk)
			var wg sync.WaitGroup
			for w := 0; w < *workers; w++ {
				wg.Add(1)
				go func() {
					defer wg.Done()
					for b := range queue {
						block := types.NewBlockWithHeader(b.header).WithBody(nil, b.uncles)
						if err := engine.VerifyUncles(cr, block); err != nil {
							fails.add(ep, int64(b.number), "uncle consensus rules and proof of work", err.Error())
						} else {
							atomic.AddInt64(&unclesOK, int64(len(b.uncles)))
						}
					}
				}()
			}
			for _, b := range jobs {
				queue <- b
			}
			close(queue)
			wg.Wait()
		}
		row.unclesOK = int(unclesOK)
		totals["unclesVerified"] += unclesOK

		keep := len(blocks) - tailKeep
		if keep < 0 {
			keep = 0
		}
		tail = append([]*blk(nil), blocks[keep:]...)
		rangeStart = false
		finish()
	}

	count := fails.n()
	status := "PASS_HEADER_CHAIN_VERIFIED"
	if count > 0 {
		status = "FAIL"
	}
	pinsSum := sha256.Sum256(pinsRaw)
	listed := fails.list
	if listed == nil {
		listed = []failure{}
	}
	result := map[string]interface{}{
		"Stage":           "C6B7D8",
		"Check":           "ERA1_HEADER_CHAIN_CONSENSUS_RULES_AND_PROOF_OF_WORK",
		"Status":          status,
		"StartedUTC":      started.Format(time.RFC3339),
		"FinishedUTC":     time.Now().UTC().Format(time.RFC3339),
		"DurationSeconds": int64(time.Since(started).Seconds()),
		"Tool":            toolInfo(),
		"Engine": "go-ethereum v1.10.26 consensus/ethash (ModeNormal): VerifyHeaders and VerifyUncles with " +
			"seal verification against params.MainnetChainConfig",
		"Inputs": map[string]interface{}{"era1Directory": filepath.Base(*era1Dir), "pinsFile": filepath.Base(*pinsPath),
			"pinsSha256": hex.EncodeToString(pinsSum[:])},
		"Range": map[string]interface{}{"firstEpoch": *from, "lastEpoch": *to,
			"firstBlock": uint64(*from) * epochSize, "lastBlock": lastBlock},
		"Counts":       totals,
		"KnownBlocks":  known,
		"Snapshot":     snapshot,
		"FailureCount": count,
		"Failures":     listed,
		"Workers":      *workers,
	}
	if *tamper >= 0 {
		result["NegativeControl"] = map[string]interface{}{"tamperedBlock": *tamper,
			"change": "one bit of the nonce flipped in memory before verification; failures are expected"}
	}
	out, _ := json.MarshalIndent(result, "", "  ")
	rf, err := os.OpenFile(filepath.Join(*outDir, resultName), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o644)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 2
	}
	rf.Write(append(out, '\n'))
	rf.Close()
	fmt.Printf("%s: %d failures, %d blocks, %d headers and %d uncles verified, %s\n", status, count,
		totals["blocks"], totals["headersVerified"], totals["unclesVerified"], time.Since(started).Round(time.Second))
	if count > 0 {
		return 1
	}
	return 0
}
