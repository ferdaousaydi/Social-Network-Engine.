"""app.py — Single-file Social Network Engine. Run: streamlit run app.py"""

import streamlit as st
import uuid, time, random, json
from dataclasses import dataclass, field
from typing import Set, List, Dict, Optional, Tuple
from collections import defaultdict, deque
from pathlib import Path

st.set_page_config(page_title="SocialNet", page_icon="🌐", layout="wide")

# ── Models ─────────────────────────────────────────────────────────────────────

@dataclass
class User:
    name: str
    age: int
    interests: Set[str] = field(default_factory=set)
    followers: Set[str] = field(default_factory=set)
    friends: Set[str] = field(default_factory=set)
    bio: str = ""
    user_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    joined_at: float = field(default_factory=time.time)

    @property
    def popularity_score(self):
        return len(self.followers) + 2 * len(self.friends)

    def to_dict(self):
        return {**self.__dict__, "interests": list(self.interests),
                "followers": list(self.followers), "friends": list(self.friends)}

    @classmethod
    def from_dict(cls, d):
        u = cls(name=d["name"], age=d["age"], bio=d.get("bio", ""),
                user_id=d.get("user_id", str(uuid.uuid4())),
                interests=set(d.get("interests", [])),
                followers=set(d.get("followers", [])),
                friends=set(d.get("friends", [])))
        u.joined_at = d.get("joined_at", time.time())
        return u

# ── Graph ──────────────────────────────────────────────────────────────────────

class SocialGraph:
    def __init__(self):
        self._users: Dict[str, User] = {}
        self._interest_index: Dict[str, Set[str]] = defaultdict(set)

    def add_user(self, u: User):
        self._users[u.user_id] = u
        for tag in u.interests:
            self._interest_index[tag.lower()].add(u.user_id)

    def get_user(self, uid): return self._users.get(uid)

    def add_friend(self, uid1, uid2):
        u1, u2 = self._users[uid1], self._users[uid2]
        u1.friends.add(uid2); u2.friends.add(uid1)
        u1.followers.add(uid2); u2.followers.add(uid1)

    def search_by_name(self, q):
        q = q.strip().lower()
        return [u for u in self._users.values() if q in u.name.lower()]

    def search_by_interests_any(self, tags):
        ids = set().union(*(self._interest_index.get(t.lower(), set()) for t in tags))
        return [self._users[uid] for uid in ids if uid in self._users]

    def sort_by_popularity(self, users=None, descending=True):
        return sorted(users or self._users.values(), key=lambda u: u.popularity_score, reverse=descending)

    def sort_by_name(self, users=None):
        return sorted(users or self._users.values(), key=lambda u: u.name.lower())

    def sort_by_age(self, users=None):
        return sorted(users or self._users.values(), key=lambda u: u.age)

    def recommend_friends(self, user_id, max_depth=2, top_n=10):
        origin = self._users[user_id]
        excluded = origin.friends | {user_id}
        queue, visited = deque(), {user_id}
        scores: Dict[str, int] = defaultdict(int)
        for fid in origin.friends:
            queue.append((fid, 1)); visited.add(fid)
        while queue:
            cid, depth = queue.popleft()
            for nid in self._users.get(cid, User("", 0)).friends:
                if nid not in visited:
                    visited.add(nid)
                    if nid not in excluded:
                        scores[nid] += 1 + len(origin.interests & self._users[nid].interests)
                    if depth < max_depth:
                        queue.append((nid, depth + 1))
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
        return [(self._users[uid], sc) for uid, sc in ranked if uid in self._users]

    def mutual_friends(self, uid1, uid2):
        u1, u2 = self._users.get(uid1), self._users.get(uid2)
        if not u1 or not u2: return []
        return [self._users[fid] for fid in u1.friends & u2.friends if fid in self._users]

    @property
    def all_users(self): return list(self._users.values())
    @property
    def all_interests(self): return sorted(self._interest_index.keys())
    @property
    def user_count(self): return len(self._users)

    def stats(self):
        return {"total_users": self.user_count,
                "total_friendships": sum(len(u.friends) for u in self._users.values()) // 2,
                "total_follows": sum(len(u.followers) for u in self._users.values()),
                "unique_interests": len(self._interest_index)}

# ── Seed data ──────────────────────────────────────────────────────────────────

FIRST = ["Alice","Bob","Carlos","Diana","Ethan","Fatima","George","Hannah","Ivan","Julia",
         "Kevin","Laura","Mohamed","Nina","Oscar","Priya","Quinn","Rosa","Samuel","Tariq",
         "Uma","Victor","Wendy","Xavier","Yasmine","Zoe","Ahmed","Beatrix","Chen","Dara"]
LAST  = ["Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis","Martinez",
         "Anderson","Taylor","Thomas","Moore","Jackson","Martin","Lee","Perez","Thompson",
         "White","Harris","Sanchez","Clark","Ramirez","Lewis","Robinson","Walker","Young"]
TAGS  = ["python","machine_learning","data_science","web_dev","music","photography",
         "cooking","travel","hiking","yoga","fitness","gaming","chess","films","design",
         "reading","writing","astronomy","biology","economics","languages","robotics","ux"]

def build_graph(n=1000, seed=42):
    rng = random.Random(seed)
    g = SocialGraph()
    for _ in range(n):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        interests = set(rng.sample(TAGS, rng.randint(2, 5)))
        i1, i2 = rng.sample(list(interests), 2)
        bio = rng.choice([f"Passionate about {i1} and {i2}.",
                          f"Building things with {i1}. Big fan of {i2}.",
                          f"{i1.title()} enthusiast. Loves {i2}."])
        g.add_user(User(name=name, age=rng.randint(16, 65), interests=interests, bio=bio))
    users = g.all_users
    for u in users:
        pool = [x for x in users if x.user_id != u.user_id and x.user_id not in u.friends]
        for target in rng.sample(pool, min(12, len(pool))):
            try: g.add_friend(u.user_id, target.user_id)
            except: pass
    return g

# ── Storage ────────────────────────────────────────────────────────────────────

STORAGE = Path("data/users.json")

def save(graph):
    STORAGE.parent.mkdir(exist_ok=True)
    STORAGE.write_text(json.dumps([u.to_dict() for u in graph.all_users], indent=2))

def load():
    if not STORAGE.exists(): return []
    return [User.from_dict(d) for d in json.loads(STORAGE.read_text())]

@st.cache_resource(show_spinner="Building social graph…")
def get_graph():
    users = load()
    if users:
        g = SocialGraph()
        for u in users: g.add_user(u)
        for u in users:
            for fid in u.friends:
                try: g.add_friend(u.user_id, fid)
                except: pass
        return g
    g = build_graph()
    save(g)
    return g

graph = get_graph()

# ── UI helpers ─────────────────────────────────────────────────────────────────

def user_card(u: User):
    st.markdown(
        f"**{u.name}** &nbsp; ⭐ {u.popularity_score} &nbsp;|&nbsp; Age {u.age} "
        f"&nbsp;|&nbsp; {len(u.friends)} friends &nbsp;|&nbsp; {len(u.followers)} followers  \n"
        f"_{' · '.join(sorted(u.interests))}_  \n{u.bio}"
    )
    st.divider()

def sorted_results(results, sort_by):
    if sort_by == "Popularity": return graph.sort_by_popularity(results)
    if sort_by == "Name":       return graph.sort_by_name(results)
    return graph.sort_by_age(results)

def pick_user(label="Select a user"):
    name = st.selectbox(label, sorted(u.name for u in graph.all_users))
    return next((u for u in graph.search_by_name(name) if u.name == name), None)

# ── Sidebar ────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🌐 SocialNet")
    st.caption(f"{graph.user_count:,} users")
    page = st.radio("", ["🏠 Dashboard","🔍 Search","👤 Profile","🤝 Recommend","➕ Add User"])

# ── Pages ──────────────────────────────────────────────────────────────────────

if page == "🏠 Dashboard":
    st.header("Network Dashboard")
    s = graph.stats()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Users", f"{s['total_users']:,}")
    c2.metric("Friendships", f"{s['total_friendships']:,}")
    c3.metric("Follows", f"{s['total_follows']:,}")
    c4.metric("Interests", s["unique_interests"])
    st.subheader("🏆 Most Popular")
    for u in graph.sort_by_popularity()[:10]:
        user_card(u)

elif page == "🔍 Search":
    st.header("Search Users")
    sort_by = st.selectbox("Sort by", ["Popularity", "Name", "Age"])
    tab1, tab2 = st.tabs(["By Name", "By Interest"])
    with tab1:
        q = st.text_input("Name", placeholder="e.g. Alice")
        if q:
            for u in sorted_results(graph.search_by_name(q), sort_by): user_card(u)
    with tab2:
        selected = st.multiselect("Interests", graph.all_interests)
        if selected:
            for u in sorted_results(graph.search_by_interests_any(selected), sort_by): user_card(u)

elif page == "👤 Profile":
    st.header("User Profile")
    u = pick_user()
    if u:
        col1, col2 = st.columns([2, 1])
        with col1:
            user_card(u)
            st.subheader("Friends")
            friends = [graph.get_user(fid) for fid in u.friends if graph.get_user(fid)]
            for f in graph.sort_by_popularity(friends)[:10]: user_card(f)
        with col2:
            st.metric("Popularity", u.popularity_score)
            st.metric("Friends", len(u.friends))
            st.metric("Followers", len(u.followers))

elif page == "🤝 Recommend":
    st.header("Friend Recommendations")
    u = pick_user("Recommend for")
    depth = st.slider("Depth (hops)", 1, 3, 2)
    top_n = st.slider("Max results", 5, 20, 10)
    if u:
        recs = graph.recommend_friends(u.user_id, max_depth=depth, top_n=top_n)
        if not recs:
            st.info("No recommendations found. Try a higher depth.")
        for rec, score in recs:
            user_card(rec)
            mutual = graph.mutual_friends(u.user_id, rec.user_id)
            shared = u.interests & rec.interests
            st.caption(f"🔗 {len(mutual)} mutual friends · 🎯 Shared: {', '.join(sorted(shared)) or 'none'}")

elif page == "➕ Add User":
    st.header("Add New User")
    with st.form("add"):
        name = st.text_input("Full name *")
        age  = st.number_input("Age *", 13, 120, 25)
        bio  = st.text_area("Bio")
        interests = set(st.multiselect("Interests", graph.all_interests))
        extra = st.text_input("Custom interests (comma-separated)")
        if st.form_submit_button("Create ✨"):
            if not name.strip():
                st.error("Name is required.")
            else:
                interests |= {t.strip().lower().replace(" ", "_") for t in extra.split(",") if t.strip()}
                new_user = User(name=name.strip(), age=int(age), bio=bio.strip(), interests=interests)
                graph.add_user(new_user)
                save(graph)
                st.success(f"Created profile for **{new_user.name}**!")
                st.balloons()
