"""Applies the Constitution Amendment Act 2025 (2025, No. 1) to constitution/constitution/ as one new commit on top of
origin/main (append-only).

    python -X utf8 tools/constitution/append.py --repo DIR --src DIR [--date ISO] [--dry-run]

What it does:

1. Reads the Act as printed by the Clerk of the Legislative Assembly ("2025, No. 1", assented 28 February 2025) from
   --src/sam240266.pdf, downloading the copy FAOLEX (FAO) holds when missing, and checks its sha256. The Act
   commences on a date nominated by the Prime Minister: 7 April 2025, as the Supreme Court recorded when it lifted
   its interim order ([2025] WSSC 32, 9 May 2025); the Court of Appeal dismissed the appeal against that ruling.
2. Applies its 31 sections to the article files, as AMEND below lists them: words substituted, omitted or inserted
   within a clause, clauses and Articles substituted, clauses repealed (kept as "(N) (repealed by ...)." as the
   consolidation does), Articles 82A and 82B renumbered 82 and 82A, and the new Article 125. Section 20 omits the
   heading "LAND AND TITLES COURT" above Article 104, which these files do not hold. Every inserted text is checked
   against the Act's text (pdftotext, whitespace and quotation marks normalised) before anything is written.
3. Updates constitution/constitution/README.md (version line, rows) and commits, authored by the Act on its
   commencement day (noon, Samoa time) and committed by Lexifina now (or at --date).

With --dry-run it writes the files and prints the commit message without committing.
"""
import argparse, hashlib, os, re, subprocess, sys, urllib.request

SOURCE = 'https://faolex.fao.org/docs/pdf/sam240266.pdf'
SHA256 = '09ef9e64ff0708c49ec8e069b9c763b901027fe6672b02a9aed311887296665b'
RETRIEVED = '2026-12-10'
IN_FORCE = '2025-04-07'
AUTHOR = ('Act 1 of 2025', 'act-2025-1@palemene.ws.invalid')
REP = '({}) (repealed by the Constitution Amendment Act 2025, No.1).'

ART68 = """# 68. Senior Judge of the Supreme Court and Acting Chief Justice
(1) The Head of State acting on the advice of the Chief Justice, may appoint a Judge of the Supreme Court as the Senior Judge of the Supreme Court.
(2) The provisions of Article 67 that relate to the tenure of office, suspension and removal of a Judge of the Supreme Court apply to the Senior Judge of the Supreme Court.
(3) While any vacancy exists in the office of the Chief Justice or during any absence from Samoa of the Chief Justice, the Senior Judge of the Supreme Court (or, if the Senior Judge is unavailable for any reason or there is a vacancy in the office of Senior Judge, the most senior Judge of the Supreme Court that is available) shall have authority to act as Chief Justice and to perform the functions of the office of the Chief Justice.
(4) Wherever by reason of illness or any cause other than absence from Samoa the Chief Justice is unable to perform the functions of the office of Chief Justice, the Head of State, acting on the advice of the Prime Minister, may authorise the Senior Judge of the Supreme Court (or, if the Senior Judge is unavailable for any reason or there is a vacancy in the office of the Senior Judge, the most senior Judge of the Supreme Court that is available) to act as Chief Justice until the Chief Justice resumes those functions, and, during that period, to perform those functions.
"""
ART75 = """# 75. Jurisdiction of Court of Appeal
(1) Subject to the provisions of this Constitution, the Court of Appeal shall have jurisdiction as may be provided by Act to hear and determine:
(a) a proceeding removed by order of the Supreme Court to the Court of Appeal; and
(b) an appeal from any decision of the Supreme Court whether in its civil or criminal jurisdiction.
(2) An appeal shall lie to the Court of Appeal from any decision of the Supreme Court in any proceeding, if the Supreme Court certifies that the case involves a substantial question of law as to the interpretation or effect of any provision of this Constitution.
(3) Where the Supreme Court has refused to give such a certificate under clause (2), the Court of Appeal may, if it is satisfied that the case involves a substantial question of law as to the interpretation or effect of any provision of this Constitution, grant special leave to appeal from that decision.
(4) Where such a certificate is given under clause (2) or such leave is granted under clause (3), any party in the case may appeal to the Court of Appeal on the ground that any such question of law has been wrongly decided and, with the leave of that Court, on any other ground.
"""
ART81 = """# 81. Salaries of Judges of the Supreme Court
(1) The salaries of the Chief Justice and Judges of the Supreme Court to whom clause (1) of Article 67 applies shall be determined by Act and shall be charged on the Treasury Fund.
(2) The salaries of such Judges of the Supreme Court shall not be diminished during their period of office, unless it is a part of a general reduction of salaries applied proportionately to all persons whose salaries are determined by Act.
"""
ART104 = """# 104. Land and Titles Courts
(1) There shall be Land and Titles Courts comprising:
(a) the Land and Titles First Court; (b) the Land and Titles High Court; and (c) the Land and Titles Court of Appeal.
(2) The Land and Titles Courts have the jurisdiction and powers in relation to Matai titles and customary land as is provided by this Constitution or any Act.
(3) Subject to clause (2), any person may apply to the Land and Titles First Court by appropriate proceedings to enforce rights derived from custom and usage in accordance with this Part.
"""
ART104B = """# 104B. Land and Titles High Court
(1) There shall be a Land and Titles High Court which is a superior court of record with original, appellate and revisional jurisdiction.
(2) The Land and Titles High Court is constituted by: (a) the President as the presiding Judge and Head of the Bench or, on the direction of the President, the Deputy President as the presiding Judge; and (b) two other members, appointed by the President, as follows (i) two Vice Presidents of the Land and Titles Courts; or
(ii) if only 1 Vice President is available, 1 Vice President and 1 other Judge of the Land and Titles First Court; or
(iii) if no Vice Presidents are available, 2 other Judges of the Land and Titles First Court.
(3) A Judge is disqualified from sitting on an appeal if he or she was a member of the Land and Titles First Court in the first hearing of the petition in the matter on appeal.
(4) Subject to the direction of the President, a Deputy President may preside over sittings of the Land and Titles High Court, and exercise such other functions of the President as may in respect of a particular case or matter be directed by the President.
(5) The Land and Titles High Court shall have: (a) jurisdiction to hear any appeals from the Land and Titles First Court in accordance with the procedure, and on the grounds, provided by an Act; and (b) for the purposes of an appeal, all the powers and jurisdiction of the Land and Titles First Court.
(6) The Land and Titles High Court has the power to: (a) dismiss or uphold the appeal; or (b) set aside, vary or reverse the decision of the Land and Titles First Court; or (c) order the Land and Titles First Court to rehear the matter; or (d) make any such order in respect of the issues on appeal as the Land and Titles High Court thinks fit; and (e) award such costs as it thinks fit.
(7) A decision of the Land and Titles High Court may be appealed to the Land and Titles Court of Appeal on grounds provided by an Act.
"""
ART104C = """# 104C. Land and Titles Court of Appeal
(1) There shall be a Land and Titles Court of Appeal which is a superior court of record with original, appellate and revisional jurisdiction.
(2) The Land and Titles Court of Appeal is constituted by: (a) the President of the Land and Titles Courts to be the Chairperson of the Court; (b) one or more Judges of the Supreme Court, to be nominated by the Chief Justice, one of whom may act as the Chairperson in the absence of the President or where the President is unavailable (including in circumstances requiring the President to recuse himself or herself); and (c) a Vice President, to be nominated by the President of the Land and Titles Court.
(3) Any 2 members of the Land and Titles Court of Appeal may exercise the powers of that Court.
(4) A member of the Land and Titles Court of Appeal is disqualified from sitting on an appeal if, in relation to any hearing of the matter, he or she was a member of the Land and Titles First Court or the Land and Titles High Court.
(5) The Land and Titles Court of Appeal shall have: (a) jurisdiction to hear any appeals from the Land and Titles High Court in accordance with the procedure, and on the grounds, provided by an Act; and (b) for the purposes of an appeal, all the powers and jurisdiction of the Land and Titles High Court and the Land and Titles First Court.
(6) The Land and Titles Court of Appeal has the power to:
(a) dismiss or uphold the appeal; or (b) set aside, vary or reverse the decision of the Land and Titles High Court; or (c) order the Land and Titles High Court to rehear the matter; or
(d) make any such order in respect of the issues on appeal as the Land and Titles Court of Appeal thinks fit; and
(e) award such costs as it thinks fit.
(7) Subject to Article 4, a decision of the Land and Titles Court of Appeal is final.
"""
ART104G = """# 104G. Salaries of the Judges of the Land and Titles Courts
(1) The salaries of the President, the Deputy President or a Vice President of the Land and Titles Courts, or a Judge of the Land and Titles First Court, shall be determined by Act and shall be charged on the Treasury Fund.
(2) The salaries of the President, the Deputy President or a Vice President of the Land and Titles Courts, or a Judge of the Land and Titles First Court, shall not be diminished during their period of office, unless it is a part of a general reduction of salaries applied proportionately to all persons whose salaries are determined by Act.
"""
ART125 = """# 125. Transitional provision relating to commencement of Constitution Amendment Act 2025
(1) In this Article:
(a) "Amendment Act" means the Constitution Amendment Act 2025;
(b) "commencement date" means the date on which the Amendment Act comes into force;
(c) "existing proceeding" means any proceeding that, immediately before the commencement date, was before the Lands and Titles Court of Appeal and Review (at any point between the filing of an appeal or an application in that Court and the final determination of that proceeding); and
(d) "original", in relation to a provision of the Constitution that is amended by the Amendment Act, means the provision as it was immediately before the commencement date.
(2) The Land and Titles Court of Appeal and Review is, on and from the commencement date, replaced by the Land and Titles Court of Appeal.
(3) Despite the amendments made by the Amendment Act, the Constitution as it was immediately before the commencement date continues to apply in respect of an existing proceeding, subject to the modifications specified in clause (5).
(4) In respect of an existing proceeding: (a) every reference to the Land and Titles Court of Appeal and Review in the Constitution as it was immediately before the commencement date must be treated as a reference to the Land and Titles Court of Appeal (subject to paragraph (c)); (b) the Land and Titles Court of Appeal has the jurisdiction and powers described under original Article 104C(6)(a), 7(a) and (8); (c) the Supreme Court has the jurisdiction and powers described in original Article 104C(6)(b), (7)(b), (9) and (10); (d) section 57 of the Land and Titles Act 2020 (now repealed) must be treated as if it had never been enacted; and (e) a party may apply to the Land and Titles Court of Appeal for directions if there is uncertainty about which Court has jurisdiction or about the next steps in the proceedings.
(5) Clauses (2) to (5) do not limit or affect any party's right to withdraw or discontinue existing proceeding in accordance with rules of the Court.
(6) Subject to clause (2), a person who, immediately before the commencement date, held office in accordance with the Constitution (as it was immediately before the commencement date), continues to hold that office on and from the commencement date in accordance with the Constitution as amended.
(7) In particular, the person who, immediately before the commencement date, is:
(a) the President of the Land and Titles Court is, on and from the commencement date, the President of the Land and Titles Courts; and
(b) the Judge of the Supreme Court that is a member of the Komisi o le Faamasinoga o Fanua ma Suafa under original Article 104E(1)(b) remains, on and from the commencement date, the Judge of the Supreme Court that is a member of the Komisi under that paragraph (as amended).
(8) Subject to clause (2), a Court that, immediately before the commencement date, was constituted and named in accordance with the Constitution (as it was immediately before the commencement date) continues, on and from the commencement date, as that Court subject to the Constitution as amended.
(9) A country that, immediately before the commencement date, was designated as an approved country in accordance with Article 66(4) is, on and from the commencement date, an approved country for the purposes of Articles 66 and 73.
(10) No act done under or in accordance with a provision of the Constitution before the commencement date is to be treated as invalid merely because the provision was amended or repealed by the Amendment Act.
"""

# (section of the Act, file, old text, new text): old must occur exactly once in the file; a whole-file entry has
# old=None. Texts the Act prints are checked against it (CHECK); the rest only remove or renumber.
AMEND = [
    (2, 'art-004.md', 'Except for judicial review matters arising from the proceedings in Part IX Land and Titles Courts, any person', 'Any person'),
    (3, 'art-065.md', 'as may be determined by the Judicial Service Commission.', 'as may be determined by Act.'),
    (4, 'art-066.md', '# 66. Constitution of the Supreme Court', '# 66. Appointment and Qualifications of the Chief Justice and Judges of the Supreme Court'),
    (4, 'art-066.md', 'acting on the advice of the Prime Minister.\n(2)', 'acting on the advice of the Prime Minister.\n(1A) The Chief Justice of the Supreme Court is, on account of holding that office, a Judge of the Supreme Court.\n(1B) Any other Judge of the Supreme Court shall be appointed by the Head of State, acting on the advice of the Judicial Service Commission.\n(2)'),
    (4, 'art-066.md', '(4) For the purposes of clause (2) of this Article,', '(4) For the purposes of this Article or clause (3) of Article 73,'),
    (5, 'art-067.md', 'clause (2)(d) of Article 73', 'clause (2) of Article 66'),
    (5, 'art-067.md', re.compile(r'^\(5\) .*$', re.M), '(5) The Head of State, acting (in the case of the Chief Justice) on the advice of the Prime Minister or (in the case of any other Judge of the Supreme Court) on the advice of the Judicial Service Commission, may at any time when the Legislative Assembly is not meeting suspend the Chief Justice or a Judge of the Supreme Court from his or her office, and such suspension, unless previously revoked shall continue in force until the end of the next ensuing session and no longer.'),
    (5, 'art-067.md', '(6) The Chief Justice shall', '(6) The Chief Justice or a Judge of the Supreme Court shall'),
    (5, 'art-067.md', ' infirmity of the body or mind, or as prescribed by Act.', ' infirmity of the body or mind.'),
    (5, 'art-067.md', re.compile(r'^\(7\) .*$', re.M), REP.format(7)),
    (6, 'art-068.md', None, ART68),
    (7, 'art-070.md', '(1) Except for Part IX Land and Titles Court and the laws administered thereunder, the Supreme Court', '(1) The Supreme Court'),
    (7, 'art-070.md', re.compile(r'^\(a\) have such original, appellate and, revisional jurisdiction; and$', re.M), '(a) have original, appellate and revisional jurisdiction as provided in this Constitution or by any Act; and'),
    (7, 'art-070.md', '(2) Except for Part IX Land and Titles Court and without', '(2) Without'),
    (7, 'art-070.md', '(3) Except for Part IX Land and Titles Court, the Head', '(3) The Head'),
    (8, 'art-072.md', 'two (2)', '2'),
    (9, 'art-073.md', 'which for this Part, shall be', 'which shall be'),
    (9, 'art-073.md', re.compile(r'\(2\) Subject to the provisions of this Part, the Judges of the Court of Appeal shall be:\n.*?Judicial Service Commission\. (?=\(3\))', re.S), '(2) Subject to the provisions of this Part, the Judges of the Court of Appeal shall be:\n(a) the Chief Justice; (b) the Judges of the Supreme Court; (c) any retired Judge of the Supreme Court appointed by the Head of State, acting on the advice of the Judicial Service Commission; and (d) such persons possessing the qualifications prescribed under the provisions of clause (2) of Article 66, as may be appointed by the Head of State, acting on the advice of the Judicial Service Commission.\n'),
    (9, 'art-073.md', ', and in his absence, the most senior Judge of the Court of Appeal', ''),
    (9, 'art-073.md', 'sub-clause (c) and (d)', 'sub-clause (c) or (d)'),
    (10, 'art-074.md', '(1) Any three (3) Judges', '(1) Any 3 Judges'),
    (10, 'art-074.md', 'one of the three (3) Court', 'one of the 3 Court'),
    (10, 'art-074.md', 'subclause (2)(c) of Article 74', 'clause (2)(d) of Article 73'),
    (10, 'art-074.md', '(2) The Judgment', '(2) The judgment'),
    (10, 'art-074.md', 'Any two (2) Judges', 'Any 2 Judges'),
    (11, 'art-075.md', None, ART75),
    (12, 'art-076.md', 'affirm, reverse, or vary the judgment', 'affirm, reverse, or vary the decision'),
    (13, 'art-077.md', 'In Articles 74, 75 and 119', 'In Articles 74, 75, 76, 104A, 104B and 119'),
    (14, 'art-079.md', '(c) a member of the public appointed by the Minister of Justice; (d) the Ombudsman (Komesina o Sulufaiga); (e) a retired Judge of the Supreme Court appointed by the Head of State, acting on the advice of Cabinet and consultations with the Chief Justice; and (f)', '(c) a member of the public appointed by Cabinet on the recommendation of the Minister of Justice; and (f)'),
    (14, 'art-079.md', re.compile(r'^\(2\) No business .*$', re.M), '(2) No business shall be transacted by the Judicial Service Commission unless the 3 members appointed under clause (1)(a) to (c) are present, and all questions proposed for decision by the Commission shall be decided by a majority of the votes of those members.'),
    (14, 'art-079.md', 'by three (3) members except the Registrar', 'by any 2 members (excluding the Registrar)'),
    (14, 'art-079.md', re.compile(r'^\(4\) The Head of State acting on the advice of the Judicial Service Commission.*\Z', re.M | re.S), '(4) Matters relating to the membership and business of the Judicial Service Commission, including appointment, tenure, and removal of the member referred to in clause (1)(c), may be provided for in an Act.\n(5) The power of appointing, promoting and transferring any judicial officer, other than the Chief Justice, and of dismissing any judicial officer, other than a Judge of the Supreme Court, is vested in the Head of State, acting on the advice of the Judicial Service Commission.\n'),
    (15, 'art-080.md', 'Senior Supreme Court Judge and every Judge', 'the Senior Judge of the Supreme Court and every other Judge'),
    (16, 'art-081.md', None, ART81),
    (17, 'art-082-a.md', '# 82A.', '# 82.'),
    (18, 'art-082-b.md', '# 82B.', '# 82A.'),
    (19, 'art-094.md', '81 and 98', '81, 99A and 104G'),
    (21, 'art-104.md', None, ART104),
    (22, 'art-104-a.md', 'shall be a court of record.', 'shall be a court of record with original jurisdiction.'),
    (22, 'art-104-a.md', '(a) the Vice President on behalf of the President as', '(a) a Vice President as'),
    (22, 'art-104-a.md', '(b) two (2) or more Judges.', '(b) two or more Judges.'),
    (22, 'art-104-a.md', 'prior to this Constitution Amendment Act 2020', 'prior to the Constitution Amendment Act 2020'),
    (22, 'art-104-a.md', re.compile(r'^\(4\) The Land and Titles First Court shall: .*$', re.M), REP.format(4)),
    (22, 'art-104-a.md', '(5) In particular the Land and Titles First Court shall have jurisdiction:', '(5) The Land and Titles First Court shall have exclusive jurisdiction:'),
    (22, 'art-104-a.md', '(c) all claims and disputes', '(c) in all claims and disputes'),
    (22, 'art-104-a.md', '(e) as may be conferred by Act.\n', '(e) as may be conferred by Act.\n(5A) Despite clause (5), any disputes relating to or arising from a lease or licensing agreement over customary land made under an Act must be determined by the Supreme Court (other than a dispute that relates to ownership of such lands which may be determined by the Land and Titles Courts).\n'),
    (22, 'art-104-a.md', '(7) The Court shall decide', '(7) Subject to clause (6), the Court shall decide'),
    (22, 'art-104-a.md', '(b) make orders that take effect to be specified', '(b) to make orders that take effect on a date to be specified'),
    (22, 'art-104-a.md', 'First Court is in accordance', 'First Court shall be in accordance'),
    (22, 'art-104-a.md', 'may be reviewed through an appeal to Land and Titles High Court.', 'may be appealed to the Land and Titles High Court.'),
    (23, 'art-104-b.md', None, ART104B),
    (24, 'art-104-c.md', None, ART104C),
    (25, 'art-104-d.md', re.compile(r'^\(1\) The Head of State, acting on the advice of the Prime Minister, may appoint a President.*?retiring age under this Article\.\n', re.M | re.S), '(1) The Head of State, acting on the advice of the Prime Minister, may appoint as the President of the Land and Titles Courts, a person:\n(a) who is a Samoan lawyer who has been practicing under the relevant Act for lawyers in Samoa, for a period of not less than 10 years; and\n(b) who holds a matai title and has rendered matai services to his or her village for a period of, or periods amounting in the aggregate to, not less than 7 years.\n(1A) The President holds office until he or she reaches the age of 68 years, provided that the Head of State, acting on the advice of the Prime Minister, may extend the period of office for not more than 12 months or for successive periods, each of not more than 12 months.\n(1B) Nothing done by the President in the performance of his or her functions is taken to be invalid by reason only that he or she has reached the retirement age under this Article.\n(1C) The President may resign from his or her office in writing addressed to the Head of State.\n'),
    (25, 'art-104-d.md', 'and such suspension, continues', 'and such suspension, unless previously revoked, continues'),
    (26, 'art-104-e.md', 'a Komisi o Auaunaga a le Faamasinoga', 'a Komisi o le Faamasinoga'),
    (26, 'art-104-e.md', '(a) the President of the Land and Titles Court, as Chairperson', '(a) the President of the Land and Titles Courts, as Chairperson'),
    (26, 'art-104-e.md', re.compile(r'^\(b\) a Supreme Court Judge as nominated by the Chief Justice; and$', re.M), '(b) a Judge of the Supreme Court nominated by the Chief Justice;'),
    (26, 'art-104-e.md', re.compile(r'^\(c\) the Chairperson of the Public Service Commission;$', re.M), '(c) a member of the public appointed by Cabinet on the recommendation of the Minister of Justice;'),
    (26, 'art-104-e.md', re.compile(r'^\(3\) A meeting of the Komisi may be called by any of the two\n\(2\) members in clause \(1\)\(a\) - \(c\)\.$', re.M), '(3) A meeting of the Komisi may be called by any 3 members other than the Registrar.'),
    (26, 'art-104-e.md', 'advice of the Komisi o le Faamasinoga o Fanua ma Suafa as may', 'advice of the Komisi as may'),
    (27, 'art-104-f.md', '(1) The President of the Land and Titles High Court,', '(1) The President of the Land and Titles Courts,'),
    (27, 'art-104-f.md', re.compile(r'^\(2\) The Chairperson and members of the Land and Titles Court of Appeal and Review .*$', re.M), REP.format(2)),
    (27, 'art-104-f.md', re.compile(r'(?<=^\(3\) )(.*?)Land and Titles High Court', re.M), r'\1Land and Titles Courts'),
    (28, 'art-104-g.md', None, ART104G),
    (29, 'art-111.md', 'the Samoan Amendment Act 1957. "Cabinet"', 'the Samoan Amendment Act 1957. "approved country" means a country designated as an approved country under clause (4) of Article 66. "Cabinet"'),
    (30, 'art-125.md', None, ART125),
    (31, 'schedules.md', 'Articles 28, 49(2), 61, 67 and 78)', 'Articles 28, 49(2), 61, 34, 80 and 104F)'),
    (31, 'schedules.md', '5. Judicial oath to be taken by Judges of the Supreme Court and Court of Appeal', '5. Judicial oath to be taken by Judges'),
]
RENAME = [('art-082-a.md', 'art-082.md'), ('art-082-b.md', 'art-082-a.md')]


def norm(t):
    t = t.replace('“', '"').replace('”', '"').replace('’', "'").replace('‘', "'")
    return re.sub(r'\s+', ' ', t).strip()


def act_text(pdf):
    raw = subprocess.run(['pdftotext', '-q', '-enc', 'UTF-8', pdf, '-'], capture_output=True, check=True).stdout
    t = raw.decode('utf-8')
    t = re.sub(r'\n\s*(\d+\s*\n\s*)?(Constitution Amendment|2025, No\. 1)\s*\n\s*(2025, No\. 1|Constitution Amendment)'
               r'\s*(\n\s*\d+\s*)?\n', '\n', t)  # running heads and page numbers
    return norm(t)


def checks(new, act):
    """The printed wording of each inserted text must be in the Act (headings are printed with a dash)."""
    for line in new.split('\n'):
        line = re.sub(r'^# (\d+[A-Z]?)\. ', r'\1. ', line).strip()
        if not line or line.startswith('(') and 'repealed by the Constitution Amendment Act 2025' in line:
            continue
        if norm(line) not in act and norm(line.split('. ', 1)[-1]) not in act:
            raise SystemExit('not in the Act: ' + line[:90])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--src', required=True)
    ap.add_argument('--date')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    pdf = os.path.join(a.src, 'sam240266.pdf')
    if not os.path.exists(pdf):
        req = urllib.request.Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as r, open(pdf, 'wb') as f:
            f.write(r.read())
    sha = hashlib.sha256(open(pdf, 'rb').read()).hexdigest()
    if sha != SHA256:
        sys.exit(f'sha256 mismatch: {sha}')
    act = act_text(pdf)
    d = os.path.join(a.repo, 'constitution', 'constitution')
    files, changed = {}, []
    for sec, name, old, new in AMEND:
        path = os.path.join(d, name)
        text = files.get(name, open(path, encoding='utf-8').read() if os.path.exists(path) else '')
        if old is None:
            checks(new, act)
            text = new
        elif isinstance(old, re.Pattern):
            if len(old.findall(text)) != 1:
                sys.exit(f's. {sec}: pattern not found once in {name}')
            if 'repealed by' not in new and '\\1' not in new:
                checks(new, act)
            text = old.sub(new, text)
        else:
            checks('\n'.join(l for l in new.split('\n') if re.match(r'^\(\d+A\) ', l)), act)
            if text.count(old) != 1:
                sys.exit(f's. {sec}: text not found once in {name}: {old[:60]}')
            text = text.replace(old, new)
        files[name] = text
        changed.append(name)
    for name, text in files.items():
        with open(os.path.join(d, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    for old, new in RENAME:
        os.replace(os.path.join(d, old), os.path.join(d, new + '.tmp'))
    for old, new in RENAME:
        os.replace(os.path.join(d, new + '.tmp'), os.path.join(d, new))
    readme(d, sorted(set(changed)))
    msg = f"""Const.: Constitution Amendment Act 2025, in force {IN_FORCE}

The Constitution Amendment Act 2025 (2025, No. 1), assented on 28 February 2025, in force on
{IN_FORCE}, the commencement date nominated by the Prime Minister (as recorded in [2025] WSSC 32).
It brings the Land and Titles Courts within the general jurisdiction of the Supreme Court and the
Court of Appeal, restates the Land and Titles High Court and replaces the Land and Titles Court of
Appeal and Review by a Land and Titles Court of Appeal (Articles 104 to 104C, 104G substituted),
changes the Judicial Service Commission and the Komisi, renumbers Articles 82A and 82B as 82 and
82A, and adds the transitional Article 125.

Text of the Act as printed by the Clerk of the Legislative Assembly, from the copy FAOLEX (FAO)
holds, retrieved {RETRIEVED}, sha256 {sha}. tools/constitution/append.py recreates this commit.

Kind: constitution
In-force: {IN_FORCE}
Act-path: constitution/constitution
Source: {SOURCE}
"""
    if a.dry_run:
        print(msg)
        return
    env = dict(os.environ, GIT_AUTHOR_NAME=AUTHOR[0], GIT_AUTHOR_EMAIL=AUTHOR[1],
               GIT_AUTHOR_DATE=f'{IN_FORCE}T12:00:00+13:00')
    if a.date:
        env['GIT_COMMITTER_DATE'] = a.date
    git = ['git', '-C', a.repo, '-c', 'user.name=Lexifina', '-c', 'user.email=samoa-law@lexifina.com']
    subprocess.run(git + ['add', '-A', 'constitution', 'tools/constitution/append.py'], check=True)
    subprocess.run(git + ['commit', '-q', '-F', '-'], input=msg.encode(), env=env, check=True)


def readme(d, changed):
    """Version line and rows of constitution/constitution/README.md for this version."""
    p = os.path.join(d, 'README.md')
    t = open(p, encoding='utf-8').read()
    t = t.replace('· 1 versions, from 2024-12-31 (latest in force: 2024-12-31)',
                  f'· 2 versions, from 2024-12-31 (latest in force: {IN_FORCE})')
    rows = t.split('\n')
    out = []
    for r in rows:
        m = re.match(r'^\| (Art\. [^|]+) \| \[([^\]]+)\]\(([^)]+)\) \| (\d+) \| ([^|]*)\|$', r)
        if m and m.group(2) in ('art-082-a.md', 'art-082-b.md'):
            continue
        if m and m.group(2) in changed:
            r = f'| {m.group(1)} | [{m.group(2)}]({m.group(3)}) | {int(m.group(4)) + 1} | {IN_FORCE} |'
        if m and m.group(2) == 'art-083.md':
            out += [f'| Art. 82 | [art-082.md](art-082.md) | 1 | {IN_FORCE} |',
                    f'| Art. 82A | [art-082-a.md](art-082-a.md) | 1 | {IN_FORCE} |']
        out.append(r)
        if m and m.group(2) == 'art-124.md':
            out.append(f'| Art. 125 | [art-125.md](art-125.md) | 1 | {IN_FORCE} |')
    if 'schedules.md' in changed:
        out = [re.sub(r'^(\| [^|]+ \| \[schedules\.md\]\(schedules\.md\) \| )(\d+)( \| )[^|]*\|$',
                      lambda m: f'{m.group(1)}{int(m.group(2)) + 1}{m.group(3)}{IN_FORCE} |', r) for r in out]
    note = (f'Version in force from {IN_FORCE}: the Constitution Amendment Act 2025 (2025, No. 1) applied to the '
            f'consolidation above, from the Act as printed by the Clerk of the Legislative Assembly (copy held by '
            f'FAOLEX: <{SOURCE}>, retrieved {RETRIEVED}, sha256 {SHA256}). tools/constitution/append.py recreates it.')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(out).rstrip('\n') + '\n\n' + note + '\n')


if __name__ == '__main__':
    main()
