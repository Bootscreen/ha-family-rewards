from uuid import uuid4

def uid():
    return uuid4().hex

def initial():
    return dict(kids={}, archive={},
                items={}, log=[], requests={}, phones=[], rev=0)

def period(item, day):
    return {"Tag":day.isoformat(),"Woche":day.strftime("%G-%V"),"Einmal":"once"}[item["cycle"]]

def still_done(item, day, completed):
    if item["cycle"] == "Alle X Tage":
        return 0 <= (day - completed).days < item["days"]
    return period(item, day) == period(item, completed)

def status(d, day):
    balances=dict.fromkeys(d.get("archive",{}) | d["kids"],0)
    done={}
    for e in d["log"]:
        balances[e["kid"]]+=e["delta"]
        item=d["items"].get(e["item"])
        if item and e["op"]=="check" and not e.get("void") and still_done(item, day, day.fromisoformat(e["at"][:10])):
            done.setdefault(e["item"],{})[e["kid"]]=e["id"]
    free=balances.copy()
    for r in d["requests"].values():
        if r["state"]=="Offen":
            free[r["kid"]]-=r["points"]
    return dict(balance=balances,free=free,done=done,day=str(day))

def require(ok, msg="Ungültige Eingabe"):
    if not ok:
        raise ValueError(msg)

def apply(d,p,now,user,admin):
    op=p["op"]
    require(admin or op in ("check","request"),"Nur für Admins")
    kid=p.get("kid")
    key=p.get("id","")
    s=status(d,now.date())
    at=now.isoformat()
    def book(k,n,title,item="",ref=""):
        d["log"].append(dict(id=uid(),kid=k,delta=n,title=title,item=item,at=at,user=user,op=op,ref=ref))
    if op=="save":
        name=p["title"].strip()
        require(0<len(name)<=100 and type(p["points"]) is int and 0<p["points"]<=100000)
        require(p["kids"] and set(p["kids"])<=d["kids"].keys())
        require(p["cycle"] in ("Tag","Woche","Einmal","Alle X Tage") and p["kind"] in ("task","reward"))
        require(not key or d["items"][key]["kind"]==p["kind"])
        item=dict(title=name,points=p["points"],all_people=bool(p.get("all_people")),kids=list(d["kids"]) if p.get("all_people") else p["kids"],kind=p["kind"],cycle=p["cycle"],shared=bool(p["shared"]))
        if p["cycle"] == "Alle X Tage":
            days = p.get("days")
            require(p["kind"] == "task" and type(days) is int and days >= 1,
                    "Bitte eine positive ganze Anzahl an Tagen eingeben")
            item["days"] = days
        d["items"][key or uid()] = item
    elif op=="delete":
        del d["items"][key]
    elif op in ("check","request"):
        i=d["items"][key]
        require(kid in d["kids"] and kid in i["kids"])
        if op=="check":
            require(i["kind"]=="task")
            done=s["done"].get(key,{})
            require(kid not in done and not (i["shared"] and done),"Bereits erledigt")
            book(kid,i["points"],i["title"],key)
        else:
            require(i["kind"]=="reward" and s["free"][kid]>=i["points"],"Nicht genug freie Punkte")
            require(not any(r["kid"]==kid and r["item"]==key and r["state"]=="Offen" for r in d["requests"].values()),"Bereits angefragt")
            rid=uid()
            d["requests"][rid]=dict(kid=kid,item=key,title=i["title"],points=i["points"],state="Offen",at=at,user=user)
            return rid
    elif op in ("approve","reject"):
        r=d["requests"][key]
        require(r["state"]=="Offen","Schon entschieden")
        if op=="approve":
            book(r["kid"],-r["points"],r["title"],r["item"],key)
        r.update(state="Genehmigt" if op=="approve" else "Abgelehnt",by=user,decided=at)
    elif op=="adjust":
        require(kid in d["kids"] and type(p["points"]) is int and 0<abs(p["points"])<=100000 and 0<len(p["title"].strip())<=100)
        book(kid,p["points"],p["title"])
    elif op=="undo":
        e=next((x for x in d["log"] if x["id"]==key),None)
        require(e and not e.get("void") and e["op"]!="undo")
        e["void"]=True
        if e["op"]=="approve":
            d["requests"][e["ref"]]["state"]="Storniert"
        book(e["kid"],-e["delta"],"Korrektur: "+e["title"],ref=key)
    else:
        raise ValueError("Unbekannte Aktion")
    if op in ("undo","adjust"):
        require(min(status(d,now.date())["free"].values())>=0,"Nicht genug freie Punkte – Reservierungen prüfen")


def select_people(data, keys):
    palette = ["#2985da", "#269863", "#db488f", "#b47721", "#8963cb"]
    colors = data.setdefault("archive", {})
    colors.update(data["kids"])
    data["kids"] = {k: colors.setdefault(k, palette[i % len(palette)]) for i, k in enumerate(keys)}
    for item in data["items"].values():
        if item.get("all_people"):
            item["kids"] = list(keys)
    data["rev"] += 1
