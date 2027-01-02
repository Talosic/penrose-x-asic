"""Conservative timed-state graph quotienting for the frozen PENROSE-X ISA.

No state is skipped and no clock cycle removed: only future-equivalent states
share physical descriptors. Arbitrary external inputs are preserved in the
ordered true/false successor relation. The original compiler validates layout.
"""
import argparse
import json
from pathlib import Path
from protocol_compile import compile_spec

def require(ok, message):
    if not ok:
        raise ValueError(message)

def describe(spec):
    require(not spec.get("phase_continuous", False),
            "phase-continuous schedules must use the original compiler")
    states = spec["states"]
    require(0 < len(states) <= 4096, "virtual state count must be 1..4096")
    names = [s["name"] for s in states]
    require(all(isinstance(n,str) and n for n in names) and len(set(names)) == len(names),
            "invalid or duplicate state names")
    require(spec.get("entry", names[0]) == names[0], "entry must be first")
    labels, edges = {}, {}
    for i,s in enumerate(states):
        n = names[i]
        action = s["action"]
        label = {k:v for k,v in s.items() if k not in ("name","next","true","false")}
        require(action in ("drive","shift_out","shift_in","open_drain_shift","wait","branch","branch_rx","halt"),
                f"{n}: unsupported action")
        if action == "halt":
            require(not any(k in s for k in ("next","true","false")), f"{n}: halt cannot have successors")
            succ = ()
        elif action in ("branch","branch_rx"):
            require("next" not in s, f"{n}: branch uses true and false")
            succ = (s.get("true"),s.get("false"))
        else:
            require("true" not in s and "false" not in s, f"{n}: nonbranch cannot have true/false")
            succ = (s.get("next",names[i+1] if i+1<len(names) else None),)
        require(all(x in names for x in succ), f"{n}: unknown successor")
        labels[n] = json.dumps(label,sort_keys=True,separators=(",",":"))
        edges[n] = succ
    reachable=set(); stack=[names[0]]
    while stack:
        n=stack.pop()
        if n not in reachable:
            reachable.add(n); stack.extend(edges[n])
    require(len(reachable)==len(names),"unreachable source state: refuse to silently discard")
    return names,labels,edges

def partition(names,labels,edges):
    def classify(keys):
        lookup={}
        return {n:lookup.setdefault(keys[n],len(lookup)) for n in names}
    groups=classify(labels)
    while True:
        updated=classify({n:(groups[n],tuple(groups[t] for t in edges[n])) for n in names})
        if updated==groups:return groups
        groups=updated

def optimize(spec):
    names,labels,edges=describe(spec)
    group=partition(names,labels,edges)
    reps={}
    for n in names:reps.setdefault(group[n],n)
    mapping={n:reps[group[n]] for n in names}
    first=mapping[names[0]]
    ordered=list(reps.values())
    # Fallthrough successors must occupy the very next physical descriptor.
    # Reject conflicts rather than introduce hidden timing changes.
    follow={}; predecessor={}
    for n in ordered:
        if len(edges[n])==2:
            f=mapping[edges[n][1]]
            require(f not in predecessor or predecessor[f]==n,
                    "quotient has conflicting branch fallthroughs; cannot lay out")
            follow[n]=f;predecessor[f]=n
    require(first not in predecessor,"entry cannot have a preceding fallthrough")
    layout=[]; seen=set()
    for head in [first]+[n for n in ordered if n!=first and n not in predecessor]:
        n=head
        while n is not None:
            require(n not in seen,"cyclic/conflicting fallthrough layout")
            layout.append(n);seen.add(n);n=follow.get(n)
    require(len(layout)==len(ordered),"cyclic fallthrough layout")
    reduced={k:v for k,v in spec.items() if k not in ("states","entry")}
    reduced["entry"]=first
    reduced["states"]=[]
    for n in layout:
        state=json.loads(labels[n]);state["name"]=n
        succ=tuple(mapping[t] for t in edges[n])
        if len(succ)==2:state.update(true=succ[0],false=succ[1])
        elif len(succ)==1:state["next"]=succ[0]
        reduced["states"].append(state)
    words,report=compile_spec(reduced)
    cert={"source_states":len(names),"quotient_states":len(layout),
          "physical_descriptors":len(words),"relation":mapping,
          "state_addresses":report["state_addresses"]}
    verify_certificate(spec,reduced,cert,words)
    return reduced,words,cert

def verify_certificate(source,reduced,cert,words):
    # Independent local simulation-relation check, not a call to partition().
    # Same action and timing label + each corresponding successor in relation
    # implies equality of named-graph traces by induction on transitions.
    a,al,ae=describe(source); b,bl,be=describe(reduced)
    require({k:v for k,v in source.items() if k not in ("states","entry")}==
            {k:v for k,v in reduced.items() if k not in ("states","entry")},
            "certificate changes global compiler settings")
    m=cert["relation"]
    require(set(m)==set(a) and set(m.values())==set(b),"relation not total/surjective")
    require(m[a[0]]==b[0],"entry relation fails")
    for n in a:
        q=m[n]
        require(al[n]==bl[q],f"{n}: action/timing mismatch")
        require(tuple(m[t] for t in ae[n])==be[q],f"{n}: successor mismatch")
    image,report=compile_spec(reduced)
    require(image==words,"physical firmware differs from checked compilation")
    require(cert["source_states"]==len(a) and cert["quotient_states"]==len(b)
            and cert["physical_descriptors"]==len(image)
            and cert["state_addresses"]==report["state_addresses"],"certificate metadata mismatch")
    return True

def main():
    p=argparse.ArgumentParser()
    p.add_argument("spec",type=Path);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--certificate",type=Path,required=True)
    p.add_argument("--reduced",type=Path,required=True)
    a=p.parse_args()
    reduced,words,cert=optimize(json.loads(a.spec.read_text()))
    for path,obj in ((a.out,words),(a.certificate,cert),(a.reduced,reduced)):
        path.write_text(json.dumps(obj,indent=2)+"\n")
    print(f"PASS: {cert['source_states']} virtual states -> {cert['physical_descriptors']} descriptors")
if __name__=="__main__":main()
