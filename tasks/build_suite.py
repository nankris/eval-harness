"""Rebuild the hand-authored suite deterministically; no model calls.

Test expected values are authored independently, never computed from references.
"""
import json
from pathlib import Path

TASKS = []

def math_task(difficulty, prompt, answer, explanation):
    TASKS.append(dict(id=f'math_{sum(t["category"] == "math" for t in TASKS)+1:02}',
        category='math', difficulty=difficulty, prompt=prompt, answer=answer,
        abs_tol=1e-6, rel_tol=1e-9, reference=f'{explanation}\nAnswer: {answer}'))

math_task('easy', 'A lab buys 7 sensor packs at 18 credits each and pays a single 11-credit delivery fee. What is the total cost?', 137, '7 × 18 + 11 = 137.')
math_task('easy', 'A queue starts with 96 jobs. Three workers each finish 17 different jobs. How many jobs remain?',45,'96 - 3 × 17 = 45.')
math_task('easy', 'A subscription costs 240 credits before a 15% discount. What is the discounted cost?',204,'240 × 0.85 = 204.')
math_task('easy', 'A bot scans 135 pages in 9 minutes at a constant rate. How many pages does it scan in 14 minutes?',210,'135 / 9 × 14 = 210.')
math_task('easy', 'Four recorded latencies are 12, 18, 21, and 29 milliseconds. What is their arithmetic mean?',20,'(12 + 18 + 21 + 29) / 4 = 20.')
math_task('medium', 'A device priced at 320 credits is discounted 25%. A tax of 8% is then charged on the discounted price. What is the final price?',259.2,'320 × 0.75 × 1.08 = 259.2.')
math_task('medium', 'A test set has 80 easy tasks and 40 hard tasks. A model passes 75% of easy tasks and 30% of hard tasks. What percentage of all tasks does it pass?',60,'(60 + 12) / 120 × 100 = 60.')
math_task('medium', 'Pipe A fills an empty tank in 6 hours; pipe B fills it in 12 hours. Both run together for 2 hours, then B stops. How many additional hours must A run to fill the tank?',3,'Together they fill half in 2 hours. A needs 3 hours for the remaining half.')
math_task('medium', 'An engineer drives 90 km at 45 km/h and then 90 km at 90 km/h. What is the average speed in km/h for the whole trip?',60,'180 km / (2 + 1) hours = 60.')
math_task('medium', 'A service bills 0.04 credits per request for the first 1500 requests and 0.025 credits for each additional request. What is the bill for 2340 requests?',81,'1500 × 0.04 + 840 × 0.025 = 81.')
math_task('medium', 'A store needs to ship 173 sensors in boxes holding at most 12 sensors. Each box costs 7 credits to ship, even when partly full. What is the total shipping cost?',105,'ceil(173 / 12) = 15 boxes; 15 × 7 = 105.')
math_task('medium', 'A classifier has 54 true positives, 18 false positives, and 9 false negatives. What is precision as a percentage?',75,'Precision = 54 / (54 + 18) × 100 = 75.')
math_task('hard', 'A server batch has 48 machines. One quarter are offline. Of those still online, one third are reserved. Each unreserved online machine runs 7 jobs per hour. How many jobs can they run in 5 hours?',840,'48 × 3/4 × 2/3 × 7 × 5 = 840.')
math_task('hard', 'A 200-liter coolant mixture contains 30% concentrate. How many liters of pure concentrate must be added to make the mixture 44% concentrate? Assume volumes add.',50,'(60 + x) / (200 + x) = 0.44 gives x = 50.')
math_task('hard', 'An experiment independently succeeds with probability 0.8 on each attempt. What is the probability of exactly two successes in three attempts? Give a decimal between 0 and 1.',0.384,'3 × 0.8² × 0.2 = 0.384.')
math_task('hard', 'A file shrinks by 20%, then grows by 25%, then shrinks by 10%. Its final size is 450 MB. What was its original size in MB?',500,'0.8 × 1.25 × 0.9 = 0.9; 450 / 0.9 = 500.')
math_task('hard', 'A project has 6 developers who finish 3 equal-sized modules per developer per week. After 2 weeks, 2 developers leave. The project requires 84 modules in total. How many additional weeks are needed at the unchanged per-developer rate?',4,'36 finished; 48 remain; 4 developers produce 12 per week, requiring 4 weeks.')
math_task('hard', 'A sensor clock gains 3 seconds per real hour. It is synchronized at noon Monday. What is its total gain in seconds at 06:00 Wednesday real time?',126,'42 real hours × 3 seconds = 126.')
math_task('hard', 'A tool license costs 180 credits annually or 19 credits per month. A team needs 8 licenses for exactly 9 months. Annual licenses cannot be prorated. What is the minimum total cost?',1368,'Monthly costs 171 per license, less than 180; 8 × 171 = 1368.')
math_task('hard', 'A database has 5000 records. On day 1, 12% are deleted and 300 new records are added. On day 2, 10% of the resulting records are deleted and 170 new records are added. How many records remain?',4400,'(5000 × 0.88 + 300) × 0.9 + 170 = 4400.')


def code_task(name, difficulty, signature, doc, source, public, hidden):
    def cases(items):
        return [dict(args=a, expected=e) for a, e in items]
    TASKS.append(dict(id=f'code_{sum(t["category"] == "code" for t in TASKS)+1:02}',
        category='code', difficulty=difficulty, prompt='Implement the specified Python function. Handle all edge cases in the contract.',
        function=name, signature=signature, docstring=doc, preserve_inputs='Do not mutate' in doc,
        public_tests=cases(public), hidden_tests=cases(hidden),
        reference='```python\n'+source.strip()+'\n```'))

code_task('sum_between','easy','sum_between(values, low, high)',
 'Return the sum of integers in values inclusively between low and high. Return 0 when low > high. Do not mutate values.',
 '''def sum_between(values, low, high):
    return sum(x for x in values if low <= x <= high)''',
 [([[1,4,7],2,7],11),([[-3,0,3],-3,0],-3)],
 [([[],0,4],0),([[2,2,3],2,2],4),([[1,2],4,1],0),([[-9,-4,-1],-8,-1],-5),([[0],0,0],0),([[100],0,99],0)])
code_task('collapse_runs','easy','collapse_runs(text)',
 'Return text with every maximal run of the same character replaced by one character. Case and whitespace are significant.',
 '''def collapse_runs(text):
    return ''.join(c for i,c in enumerate(text) if i == 0 or c != text[i-1])''',
 [(['aaabbcaa'],'abca'),(['book'],'bok')],
 [([''],''),(['x'],'x'),(['   a  '],' a '),(['AaAA'],'AaA'),(['112211'],'121'),(['ééßß'],'éß')])
code_task('rotate_right','easy','rotate_right(values, k)',
 'Return a new list rotated right by integer k positions. Negative k rotates left. Empty input returns [].',
 '''def rotate_right(values, k):
    if not values:
        return []
    k %= len(values)
    return values[-k:] + values[:-k] if k else values[:]''',
 [([[1,2,3],1],[3,1,2]),([[4,5,6,7],2],[6,7,4,5])],
 [([[],3],[]),([[1],99],[1]),([[1,2,3],0],[1,2,3]),([[1,2,3],-1],[2,3,1]),([[1,2,3],7],[3,1,2]),([[1,2],-4],[1,2])])
code_task('first_unique','easy','first_unique(values)',
 'Return the first integer occurring exactly once in the list, or None if there is none.',
 '''def first_unique(values):
    from collections import Counter
    counts = Counter(values)
    return next((x for x in values if counts[x] == 1), None)''',
 [([[4,2,4,3]],2),([[8,8]],None)],
 [([[]],None),([[0]],0),([[-1,2,-1,0]],2),([[3,3,2,2,1]],1),([[5,6,5,6]],None),([[7,8,9]],7)])
code_task('signed_chunks','medium','signed_chunks(values)',
 'Split integers into maximal contiguous runs having the same sign: negative, zero, or positive. Return a list of lists; empty input returns [].',
 '''def signed_chunks(values):
    result = []
    for x in values:
        sign = (x > 0) - (x < 0)
        if not result or sign != ((result[-1][-1] > 0) - (result[-1][-1] < 0)):
            result.append([])
        result[-1].append(x)
    return result''',
 [([[1,2,-1,-3,4]],[[1,2],[-1,-3],[4]]),([[0,0,2]],[[0,0],[2]])],
 [([[]],[]),([[0]],[[0]]),([[-1,0,-2]],[[-1],[0],[-2]]),([[2,0,3]],[[2],[0],[3]]),([[-2,-3]],[[-2,-3]]),([[1,-1,0,1]],[[1],[-1],[0],[1]])])
code_task('merge_touching','medium','merge_touching(intervals)',
 'Each interval is [start,end] with start <= end. Return sorted merged intervals, merging overlapping or endpoint-touching intervals. Empty input returns [].',
 '''def merge_touching(intervals):
    result = []
    for a,b in sorted(intervals):
        if result and a <= result[-1][1]:
            result[-1][1] = max(result[-1][1], b)
        else:
            result.append([a,b])
    return result''',
 [([[[1,3],[3,5],[8,9]]],[[1,5],[8,9]]),([[[5,6],[1,2]]],[[1,2],[5,6]])],
 [([[]],[]),([[[2,2]]],[[2,2]]),([[[1,9],[2,3]]],[[1,9]]),([[[0,1],[1,2],[2,3]]],[[0,3]]),([[[-3,-1],[-2,0]]],[[-3,0]]),([[[4,5],[4,5]]],[[4,5]])])
code_task('balanced_prefix','medium','balanced_prefix(text)',
 'Text consists only of parentheses. Return the length of its longest prefix that is a valid balanced-parentheses string. If no nonempty valid prefix exists, return 0.',
 '''def balanced_prefix(text):
    balance = best = 0
    for i,c in enumerate(text):
        balance += 1 if c == '(' else -1
        if balance < 0:
            break
        if balance == 0:
            best = i+1
    return best''',
 [(['()(()'],2),(['(())()'],6)],
 [([''],0),([')('],0),(['(()'],0),(['())()'],2),(['(()())('],6),(['((()))'],6)])
code_task('window_peaks','medium','window_peaks(values, width)',
 'Return the maximum of every contiguous window of size width. If width <= 0 or width > len(values), return [].',
 '''def window_peaks(values, width):
    if width <= 0 or width > len(values):
        return []
    return [max(values[i:i+width]) for i in range(len(values)-width+1)]''',
 [([[1,4,2,3],2],[4,4,3]),([[5,1,7],3],[7])],
 [([[],1],[]),([[1,2],0],[]),([[1,2],3],[]),([[-5,-2,-7],2],[-2,-2]),([[3,1],1],[3,1]),([[1],-1],[])])
code_task('version_compare','medium','version_compare(left, right)',
 'Versions contain nonnegative decimal components separated by dots. Compare numerically, padding missing trailing components with zeros. Return -1, 0, or 1.',
 '''def version_compare(left, right):
    a = [int(x) for x in left.split('.')]
    b = [int(x) for x in right.split('.')]
    n = max(len(a),len(b))
    a += [0]*(n-len(a)); b += [0]*(n-len(b))
    return (a > b) - (a < b)''',
 [(['1.2','1.10'],-1),(['2.0','2'],0)],
 [(['0','0.0.0'],0),(['01.002','1.2'],0),(['1.0.1','1'],1),(['3','2.99'],1),(['1.2.0.0','1.2'],0),(['0.9','1'],-1)])
code_task('dedupe_latest','medium','dedupe_latest(values)',
 'Return integers keeping only their last occurrence, in order of those last occurrences.',
 '''def dedupe_latest(values):
    seen = set(); result = []
    for x in reversed(values):
        if x not in seen:
            seen.add(x); result.append(x)
    return result[::-1]''',
 [([[1,2,1,3,2]],[1,3,2]),([[4,5,6]],[4,5,6])],
 [([[]],[]),([[7,7,7]],[7]),([[0,-1,0]],[-1,0]),([[1,2,3,1]],[2,3,1]),([[2,1,2,1]],[2,1]),([[9]],[9])])
code_task('missing_ranges','hard','missing_ranges(values, low, high)',
 'Return inclusive [start,end] ranges of all integers in [low,high] absent from values. Ignore duplicates and out-of-range values; output ascending ranges. If low > high return [].',
 '''def missing_ranges(values, low, high):
    result = []; cursor = low
    for x in sorted(set(v for v in values if low <= v <= high)):
        if cursor < x:
            result.append([cursor,x-1])
        cursor = x+1
    if cursor <= high:
        result.append([cursor,high])
    return result''',
 [([[2,4],1,5],[[1,1],[3,3],[5,5]]),([[1,2,3],1,3],[])],
 [([[],0,2],[[0,2]]),([[],3,1],[]),([[9,-5,1,1],0,2],[[0,0],[2,2]]),([[0],0,0],[]),([[],4,4],[[4,4]]),([[-2,0],-3,1],[[-3,-3],[-1,-1],[1,1]])])
code_task('nearest_slot','medium','nearest_slot(slots, target)',
 'Return the integer slot closest to target. Break distance ties by choosing the smaller slot. Empty slots returns None. Input may be unsorted.',
 '''def nearest_slot(slots, target):
    return min(slots, key=lambda x: (abs(x-target), x)) if slots else None''',
 [([[2,8,12],7],8),([[1,5],3],1)],
 [([[],2],None),([[7],-9],7),([[10,0],5],0),([[-4,-2],-3],-4),([[2,2,3],2],2),([[100,-100,1],0],1)])
code_task('decode_runs','hard','decode_runs(text)',
 'Decode concatenated runs consisting of a single ASCII letter followed by a positive decimal count (multiple digits allowed, no leading zeros). Empty string decodes to empty string. Return None for any invalid encoding. Counts are at most 100.',
 '''def decode_runs(text):
    import re
    parts = list(re.finditer(r'([A-Za-z])([1-9][0-9]*)', text))
    if ''.join(m.group(0) for m in parts) != text:
        return None
    if any(int(m.group(2)) > 100 for m in parts):
        return None
    return ''.join(m.group(1)*int(m.group(2)) for m in parts)''',
 [(['a2B3'],'aaBBB'),(['z1'],'z')],
 [([''],''),(['a10'],'aaaaaaaaaa'),(['a0'],None),(['a01'],None),(['2a'],None),(['a2!'],None),(['a'],None),(['a101'],None)])
code_task('best_streak','hard','best_streak(values)',
 'Return the largest sum of a nonempty contiguous subarray. For empty input return None. Integers may all be negative.',
 '''def best_streak(values):
    if not values:
        return None
    best = current = values[0]
    for x in values[1:]:
        current = max(x,current+x); best = max(best,current)
    return best''',
 [([[2,-3,4,5,-2]],9),([[1,2,3]],6)],
 [([[]],None),([[-5,-2,-7]],-2),([[0]],0),([[-9]],-9),([[5,-10,6]],6),([[3,-1,3,-1,3]],7)])
code_task('stable_top','hard','stable_top(values, k)',
 'Return at most k distinct integers ranked by descending frequency, breaking frequency ties by first appearance in values. If k <= 0 return [].',
 '''def stable_top(values, k):
    from collections import Counter
    if k <= 0:
        return []
    counts = Counter(values)
    first = {}
    for i,x in enumerate(values):
        first.setdefault(x,i)
    return sorted(counts,key=lambda x: (-counts[x],first[x]))[:k]''',
 [([[3,1,3,2,1,3],2],[3,1]),([[9,8,7],2],[9,8])],
 [([[],2],[]),([[1,1],0],[]),([[2,1,1,2],2],[2,1]),([[4,4,5],8],[4,5]),([[-1,0,-1,0,2],2],[-1,0]),([[3],-1],[])])
code_task('transpose_ragged','hard','transpose_ragged(rows, fill)',
 'Transpose possibly ragged rows into columns, padding missing cells with fill. Return [] if all rows are empty or there are no rows.',
 '''def transpose_ragged(rows, fill):
    width = max(map(len,rows), default=0)
    return [[row[i] if i < len(row) else fill for row in rows] for i in range(width)]''',
 [([[[1,2],[3]],0],[[1,3],[2,0]]),([[[1],[2],[3]],None],[[1,2,3]])],
 [([[],0],[]),([[[],[]],9],[]),([[[],[4,5]],-1],[[-1,4],[-1,5]]),([[[0,0]],None],[[0],[0]]),([[[1],[],[2,3]],None],[[1,None,2],[None,None,3]])])
code_task('cooldown_accept','hard','cooldown_accept(times, gap)',
 'Times is a nondecreasing list of integer timestamps; gap is nonnegative. Accept the first time and then each time at least gap after the last ACCEPTED time. Return accepted timestamps. With gap 0 accept duplicates.',
 '''def cooldown_accept(times, gap):
    result = []
    for t in times:
        if not result or t-result[-1] >= gap:
            result.append(t)
    return result''',
 [([[1,2,4,7],3],[1,4,7]),([[0,5,6,10],5],[0,5,10])],
 [([[],3],[]),([[1,1,1],0],[1,1,1]),([[1,1,2],1],[1,2]),([[-4,-2,0],4],[-4,0]),([[0,2,3,4],4],[0,4]),([[9],100],[9])])
code_task('flatten_paths','hard','flatten_paths(tree)',
 'Tree is a dict with string keys and integer leaves or nested dicts. Keys contain no dots. Return a dict mapping dot-joined leaf paths to values. Empty nested dicts contribute no entries.',
 '''def flatten_paths(tree):
    result = {}
    def walk(node, prefix):
        for key,value in node.items():
            path = prefix + '.' + key if prefix else key
            if isinstance(value,dict):
                walk(value,path)
            else:
                result[path] = value
    walk(tree,'')
    return result''',
 [([{'a':{'b':2},'c':3}],{'a.b':2,'c':3}),([{'x':1}],{'x':1})],
 [([{}],{}),([{'a':{}}],{}),([{'a':{'b':{'c':0}}}],{'a.b.c':0}),([{'a':{'x':1},'b':{'x':2}}],{'a.x':1,'b.x':2}),([{'n':-2,'z':{}}],{'n':-2})])
code_task('pair_count','hard','pair_count(values, target)',
 'Count pairs of distinct indices i < j with values[i] + values[j] == target. Count duplicate values by index, not just unique value pairs.',
 '''def pair_count(values, target):
    seen = {}; total = 0
    for x in values:
        total += seen.get(target-x,0)
        seen[x] = seen.get(x,0)+1
    return total''',
 [([[1,2,3,4],5],2),([[2,2,2],4],3)],
 [([[],0],0),([[2],4],0),([[0,0,0,0],0],6),([[-1,1,-1,1],0],4),([[1,1,2,2],3],4),([[5,6],1],0)])
code_task('dependency_order','hard','dependency_order(nodes, edges)',
 'Nodes is a list of distinct strings. Edges [a,b] mean a must precede b; endpoints are in nodes. Return a topological ordering, always choosing the lexicographically smallest currently available node. Ignore duplicate edges. Return None on any cycle.',
 '''def dependency_order(nodes, edges):
    import heapq
    outgoing = {n:set() for n in nodes}; degree = {n:0 for n in nodes}
    for a,b in edges:
        if b not in outgoing[a]:
            outgoing[a].add(b); degree[b] += 1
    ready = [n for n in nodes if degree[n] == 0]; heapq.heapify(ready)
    result = []
    while ready:
        n = heapq.heappop(ready); result.append(n)
        for b in outgoing[n]:
            degree[b] -= 1
            if degree[b] == 0:
                heapq.heappush(ready,b)
    return result if len(result) == len(nodes) else None''',
 [([['b','a','c'],[['a','c']]],['a','b','c']),([['a','b'],[['a','b'],['b','a']]],None)],
 [([[],[]],[]),([['a'],[['a','a']]],None),([['c','b','a'],[]],['a','b','c']),([['a','b'],[['a','b'],['a','b']]],['a','b']),([['a','b','c'],[['c','a']]],['b','c','a']),([['a','b','c'],[['b','c'],['c','b']]],None)])

# Twenty distinct fictional editorial briefs, not parameter substitutions.
DIGESTS = [
 ('easy','Morning lab notes',[
 'Aster released a tiny language model with 12 supported languages.',
 'Birch opened 3 regional data centers for researchers.',
 'Cobalt cut inference latency by 18 percent in its internal benchmark.',
 'Dune announced a gaming headset; omit this consumer item.'],
 ['Aster supports 12 languages.','Birch opened 3 research data centers.'],['Aster','12','Birch','3'],['Dune'],12,40),
 ('easy','Open tools update',[
 'Forge published its compiler under an open license.',
 'Grove added 8 languages to its documentation site.',
 'Harbor scheduled maintenance for Friday.',
 'Iris teased an unreleased phone case.'],
 ['Forge opened its compiler source.','Grove added 8 documentation languages.'],['Forge','Grove','8'],['Iris'],10,32),
 ('easy','Robotics desk',[
 'Juniper tested 6 warehouse robots in a supervised trial.',
 'Kite released a robot safety checklist.',
 'Lumen opened a robotics museum exhibition.',
 'Mica announced a new office lease.'],
 ['Juniper tested 6 warehouse robots.','Kite released a safety checklist.'],['Juniper','6','Kite'],['Mica'],10,30),
 ('easy','Data newsletter',[
 'Nori published a dataset with 240 labeled satellite images.',
 'Opal corrected timestamps in its public weather archive.',
 'Pine launched a dataset search portal.',
 'Quartz sponsored a sailing tournament.'],
 ['Nori published 240 labeled satellite images.','Opal corrected weather archive timestamps.','Pine launched dataset search.'],['Nori','240','Opal','Pine'],['Quartz'],10,36),
 ('easy','Research bulletin',[
 'Rill replicated an audio study across 5 microphones.',
 'Sable shared reproducibility scripts.',
 'Tern opened registration for a research seminar.',
 'Umber released a decorative keyboard.'],
 ['Rill tested 5 microphones.','Sable shared reproducibility scripts.'],['Rill','5','Sable'],['Umber'],9,32),
 ('medium','Infrastructure watch',[
 'Vale lowered backup recovery time to 14 minutes.',
 'Willow added 2 availability zones.',
 'Xeno reported a resolved storage outage.',
 'Yarrow published an energy dashboard.',
 'Zephyr promoted a limited edition mug.'],
 ['Vale cut recovery to 14 minutes.','Willow added 2 availability zones.','Xeno resolved a storage outage.'],['Vale','14','Willow','2','Xeno'],['Zephyr','Yarrow'],8,32),
 ('medium','AI classroom update',[
 'Atlas launched a tutor pilot in 9 classrooms.',
 'Beacon released teacher controls for hints.',
 'Cedar published an evaluation rubric.',
 'Delta proposed student retention for 30 days; exclude this proposal.',
 'Elm announced a campus concert.'],
 ['Atlas piloted tutors in 9 classrooms.','Beacon added teacher hint controls.','Cedar published an evaluation rubric.'],['Atlas','9','Beacon','Cedar'],['Delta','30','Elm'],8,34),
 ('medium','Security patch digest',[
 'Fjord patched 4 parser defects.',
 'Glint rotated signing keys after a drill.',
 'Haven published a dependency audit.',
 'Indigo scheduled an employee picnic.',
 'Jade withdrew an unverified vulnerability rumor.'],
 ['Fjord patched 4 parser defects.','Glint rotated signing keys.','Haven published a dependency audit.'],['Fjord','4','Glint','Haven'],['Indigo','Jade'],7,32),
 ('medium','Accessible computing',[
 'Knoll added captions in 11 languages.',
 'Lotus launched keyboard navigation fixes.',
 'Mesa tested screen reader compatibility.',
 'Nimbus announced a sales contest.',
 'Orbit previewed an unrelated logo redesign.'],
 ['Knoll captions support 11 languages.','Lotus fixed keyboard navigation.','Mesa tested screen reader compatibility.'],['Knoll','11','Lotus','Mesa'],['Nimbus','Orbit'],7,34),
 ('medium','Chip lab report',[
 'Prism measured 22 watts on its prototype accelerator.',
 'Quill shared thermal testing procedures.',
 'Reed shipped 7 engineering samples.',
 'Spruce projected sales without evidence; exclude the projection.',
 'Thistle opened a staff cafeteria.'],
 ['Prism measured 22 watts.','Quill shared thermal testing procedures.','Reed shipped 7 engineering samples.'],['Prism','22','Quill','Reed','7'],['Spruce','Thistle'],7,30),
 ('medium','Search quality desk',[
 'Ulna evaluated retrieval on 160 queries.',
 'Violet published error annotations.',
 'Wren added language filters.',
 'Xylem retracted its earlier ranking claim.',
 'Yew hosted an investor dinner.',
 'Zinc archived an old benchmark.'],
 ['Ulna evaluated 160 retrieval queries.','Violet published error annotations.','Wren added language filters.'],['Ulna','160','Violet','Wren'],['Xylem','Yew','Zinc'],7,32),
 ('medium','Climate compute notes',[
 'Aurora reduced cooling water use by 16 percent.',
 'Bramble measured hourly power demand.',
 'Cirrus shared a workload scheduler.',
 'Drift published a procurement calendar.',
 'Estuary advertised carbon claims without measurements.'],
 ['Aurora cut cooling water use 16 percent.','Bramble measured hourly power demand.','Cirrus shared a workload scheduler.'],['Aurora','16','Bramble','Cirrus'],['Estuary','Drift'],8,34),
 ('hard','Model evaluation brief',[
 'Flint evaluated 3 models on an unpublished task set.',
 'Granite found 12 contaminated samples.',
 'Hearth released corrected evaluation scripts.',
 'Islet warned that its prior score was withdrawn.',
 'Jasper proposed a new scoring metric.',
 'Kestrel advertised a guaranteed perfect score; exclude the advertisement.'],
 ['Flint evaluated 3 models.','Granite found 12 contaminated samples.','Hearth corrected evaluation scripts.','Jasper proposed a scoring metric.'],['Flint','3','Granite','12','Hearth','Jasper'],['Islet','Kestrel'],6,28),
 ('hard','Edge deployment notes',[
 'Lagoon ran an offline assistant on 2 gigabytes of memory.',
 'Marsh reduced package size to 90 megabytes.',
 'Nectar added local audit logs.',
 'Osprey released rollback tooling.',
 'Pebble announced a cloud-only demo, outside this brief.',
 'Raven revealed a new company slogan.'],
 ['Lagoon used 2 gigabytes offline.','Marsh packages require 90 megabytes.','Nectar added local audit logs.','Osprey released rollback tooling.'],['Lagoon','2','Marsh','90','Nectar','Osprey'],['Pebble','Raven'],6,28),
 ('hard','Speech systems watch',[
 'Sorrel tested speech recognition with 45 speakers.',
 'Tamarind released accent coverage statistics.',
 'Upland cut median latency to 80 milliseconds.',
 'Verbena added local transcription export.',
 'Wattle withdrew its accuracy announcement.',
 'Xenia launched a music merchandise store.'],
 ['Sorrel tested 45 speakers.','Tamarind released accent coverage statistics.','Upland latency reached 80 milliseconds.','Verbena added local transcription export.'],['Sorrel','45','Tamarind','Upland','80','Verbena'],['Wattle','Xenia'],6,28),
 ('hard','Database reliability',[
 'Yucca validated 7 restore drills.',
 'Zinnia fixed transaction replay ordering.',
 'Acorn reduced replica lag to 4 seconds.',
 'Bay added checksums to snapshots.',
 'Clover published an unrelated hiring plan.',
 'Dogwood withdrew a performance graph.',
 'Elder scheduled a user forum.'],
 ['Yucca validated 7 restore drills.','Zinnia fixed transaction replay ordering.','Acorn replica lag reached 4 seconds.','Bay added snapshot checksums.'],['Yucca','7','Zinnia','Acorn','4','Bay'],['Clover','Dogwood','Elder'],7,28),
 ('hard','Scientific software',[
 'Fern released a solver with 6 precision modes.',
 'Ginkgo documented convergence failures.',
 'Hazel added deterministic random seeds.',
 'Ivy verified 28 regression cases.',
 'Laurel claimed unexplained universal speedups; omit it.',
 'Magnolia announced an office party.',
 'Nutmeg refreshed its website colors.'],
 ['Fern offers 6 precision modes.','Ginkgo documented convergence failures.','Hazel added deterministic random seeds.','Ivy verified 28 regression cases.'],['Fern','6','Ginkgo','Hazel','Ivy','28'],['Laurel','Magnolia','Nutmeg'],6,28),
 ('hard','Agent tooling report',[
 'Olive limited each agent to 15 tool calls.',
 'Poplar added a human review checkpoint.',
 'Redwood logged failed tool invocations.',
 'Sequoia tested 32 recovery scenarios.',
 'Teak proposed unrestricted shell access; omit this proposal.',
 'Walnut advertised a token giveaway.',
 'Ash delayed its product launch.'],
 ['Olive caps agents at 15 calls.','Poplar added human review checkpoints.','Redwood logs failed tool invocations.','Sequoia tested 32 recovery scenarios.'],['Olive','15','Poplar','Redwood','Sequoia','32'],['Teak','Walnut','Ash'],7,28),
 ('hard','Privacy engineering',[
 'Balsa tested deletion across 18 replicas.',
 'Cypress added purpose labels to records.',
 'Ebony shortened retention to 6 days.',
 'Hemlock published audit evidence.',
 'Ironwood claimed anonymity without testing; exclude it.',
 'Kapok announced a pricing survey.',
 'Larch changed its logo.',
 'Mahogany opened an event lounge.'],
 ['Balsa tested deletion across 18 replicas.','Cypress added record purpose labels.','Ebony retention is 6 days.','Hemlock published audit evidence.'],['Balsa','18','Cypress','Ebony','6','Hemlock'],['Ironwood','Kapok','Larch','Mahogany'],7,28),
 ('hard','Multimodal research',[
 'Palm evaluated 64 paired image and audio clips.',
 'Rowan published modality ablations.',
 'Sycamore found 9 mislabeled clips.',
 'Tupelo corrected the dataset manifest.',
 'Wenge withdrew its leaderboard entry.',
 'Yulan announced a holiday schedule.',
 'Zelkova promoted a souvenir sale.',
 'Aspen released an unrelated travel app.'],
 ['Palm evaluated 64 multimodal clips.','Rowan published modality ablations.','Sycamore found 9 mislabeled clips.','Tupelo corrected the dataset manifest.'],['Palm','64','Rowan','Sycamore','9','Tupelo'],['Wenge','Yulan','Zelkova','Aspen'],6,28),
]

for i, (difficulty, topic, items, bullets, required, forbidden, words, chars) in enumerate(DIGESTS,1):
    constraints = dict(bullet_count=len(bullets), max_words=words, title_max_chars=chars,
                       required_terms=required, forbidden_terms=forbidden)
    text = ['Use exactly the keys "title" and "bullets". The title must be a nonempty string; bullets must be an array of nonempty strings.',
            f'Exactly {len(bullets)} bullets; each at most {words} whitespace-separated words.',
            f'Title at most {chars} characters, including spaces.',
            'Mention all of these whole terms in the bullets (case-insensitive): '+', '.join(required)+'.',
            'Do not mention any of these whole terms anywhere in title or bullets (case-insensitive): '+', '.join(forbidden)+'.']
    title = topic
    if difficulty != 'easy':
        constraints['ordered_terms'] = [b.split()[0] for b in bullets]
        text.append('Bullet order: bullet '+ '; bullet '.join(f'{j+1} must mention {term}' for j,term in enumerate(constraints['ordered_terms']))+'.')
    if difficulty == 'hard':
        constraints['title_prefix'] = 'Brief:'
        title = 'Brief: '+topic.split()[0]
        text.append('Title must start with the exact case-sensitive prefix "Brief:".')
    TASKS.append(dict(id=f'digest_{i:02}',category='digest',difficulty=difficulty,
        prompt=f'Write a concise daily digest for the {topic.lower()} desk. Use the supplied fictional facts.',
        items=items,constraints=constraints,constraint_text=text,
        reference=json.dumps(dict(title=title,bullets=bullets),ensure_ascii=False)))

if __name__ == '__main__':
    assert len(TASKS) == 60
    Path(__file__).with_name('suite.jsonl').write_text(''.join(json.dumps(t,ensure_ascii=False)+'\n' for t in TASKS))
