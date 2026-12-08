from pathlib import Path
import json, os, html, shutil, re
from truckee import render as render_truckee
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dist'
BASE=os.getenv('SITE_URL','https://saski-institute-pbc.github.io/saski-website').rstrip('/')
PUBLIC=os.getenv('SITE_INDEXABLE','false').lower()=='true'
GA_ID=os.getenv('GOOGLE_ANALYTICS_ID','G-KN2FB37JB4').strip()
STORYBOOK_URL='https://docs.google.com/presentation/d/e/2PACX-1vTM1NK88qdqq08BjEoZ3kNQCHr3UKYHcXfRjT_7R8erHKQBA3bnmdIG0dAtt75GjoeFXLf22l2wKUw8/pub?start=false&loop=false&delayms=10000'
if GA_ID and not re.fullmatch(r'G-[A-Z0-9]+', GA_ID):
    raise ValueError('GOOGLE_ANALYTICS_ID must be a GA4 Measurement ID beginning with G-')
PREFIX=__import__('urllib.parse',fromlist=['urlparse']).urlparse(BASE).path.rstrip('/')
def url(path=''):
    path=path.strip('/')
    if '#' in path:
        route,anchor=path.split('#',1)
        return PREFIX+'/'+route.strip('/')+'/#'+anchor
    return PREFIX+'/'+path+('/' if path else '')
def link(path,label,cls=''): return f'<a class="{cls}" href="{url(path)}">{label}</a>'
def cards(items): return '<div class="cards'+(' product-grid' if len(items)==4 else '')+'">'+''.join(f'<article class="card"><span class="eyebrow">{n:02d} / {k}</span><h3>{t}</h3><p>{d}</p>{link(p,"Explore "+t+" <span aria-hidden=\"true\">↗</span>","text-link") if p else ""}</article>' for n,(k,t,d,p) in enumerate(items,1))+'</div>'
def section(k,t,body,cls=''): return f'<section class="section {cls}"><div class="wrap"><div class="section-heading"><p class="eyebrow">{k}</p><h2>{t}</h2></div>{body}</div></section>'
def legal_inline(text):
    text=text.replace(r'\[','[').replace(r'\]',']')
    text=html.escape(text)
    text=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<a href="\2" target="_blank" rel="noopener">\1</a>',text)
    text=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',text)
    text=re.sub(r'\[([^\[\]]+)\]',r'<mark class="legal-placeholder">[\1]</mark>',text)
    text=text.replace('info@saski.io','<a href="mailto:info@saski.io">info@saski.io</a>')
    text=text.replace('www.saski.io','<a href="https://www.saski.io">www.saski.io</a>')
    return text
def legal_markdown(text):
    lines=text.splitlines(); out=[]; i=0
    def structural(value):
        return not value or value.startswith('#') or value.startswith('|') or value.startswith('- ') or re.match(r'^\d+\. ',value)
    while i < len(lines):
        line=lines[i].strip()
        if not line: i+=1; continue
        if line.startswith('### '):
            title=line[4:]; slug=re.sub(r'[^a-z0-9]+','-',title.lower()).strip('-')
            out.append(f'<h3 id="{slug}">{legal_inline(title)}</h3>'); i+=1; continue
        if line.startswith('## '):
            title=line[3:]; slug=re.sub(r'[^a-z0-9]+','-',title.lower()).strip('-')
            out.append(f'<h2 id="{slug}">{legal_inline(title)}</h2>'); i+=1; continue
        if line.startswith('# '):
            title=line[2:]; slug=re.sub(r'[^a-z0-9]+','-',title.lower()).strip('-')
            out.append(f'<h2 class="major-heading" id="{slug}">{legal_inline(title)}</h2>'); i+=1; continue
        if line.startswith('|') and i+1 < len(lines) and re.match(r'^\|?\s*:?-+',lines[i+1].strip()):
            headers=[c.strip() for c in line.strip('|').split('|')]; i+=2; rows=[]
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')]); i+=1
            head=''.join(f'<th scope="col">{legal_inline(c)}</th>' for c in headers)
            body=''.join('<tr>'+''.join(f'<td>{legal_inline(c)}</td>' for c in row)+'</tr>' for row in rows)
            out.append(f'<div class="legal-table-scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'); continue
        if line.startswith('- '):
            items=[]
            while i < len(lines) and lines[i].strip().startswith('- '):
                items.append('<li>'+legal_inline(lines[i].strip()[2:])+'</li>'); i+=1
            out.append('<ul>'+''.join(items)+'</ul>'); continue
        if re.match(r'^\d+\. ',line):
            items=[]
            while i < len(lines) and re.match(r'^\d+\. ',lines[i].strip()):
                items.append('<li>'+legal_inline(re.sub(r'^\d+\. ','',lines[i].strip()))+'</li>'); i+=1
            out.append('<ol>'+''.join(items)+'</ol>'); continue
        paragraph=[line]; i+=1
        while i < len(lines) and not structural(lines[i].strip()):
            paragraph.append(lines[i].strip()); i+=1
        out.append('<p>'+legal_inline(' '.join(paragraph))+'</p>')
    return ''.join(out)
def article_inline(text):
    text=(text.replace(r'\.', '.').replace(r'\&', '&').replace(r'\$', '$')
              .replace(r'\[', '[').replace(r'\]', ']'))
    text=html.escape(text)
    text=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<a href="\2" target="_blank" rel="noopener">\1</a>',text)
    text=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',text)
    text=re.sub(r'(?<!\*)\*([^*]+?)\*(?!\*)',r'<em>\1</em>',text)
    return text
def article_markdown(text):
    lines=text.splitlines(); out=[]; i=0
    def clean_heading(value): return value.strip().strip('*').strip()
    while i < len(lines):
        line=lines[i].strip()
        if not line: i+=1; continue
        if line.startswith('### '):
            out.append('<h2>'+article_inline(clean_heading(line[4:]))+'</h2>'); i+=1; continue
        if line.startswith('## '):
            out.append('<h2>'+article_inline(clean_heading(line[3:]))+'</h2>'); i+=1; continue
        numbered=re.match(r'^\*\*(\d+)\\?\.\s+(.+?)\*\*\s*$',line)
        if numbered:
            out.append(f'<h2><span>{numbered.group(1).zfill(2)}</span>{article_inline(numbered.group(2))}</h2>'); i+=1; continue
        if line.startswith('**') and line.endswith('**'):
            value=clean_heading(line)
            out.append(('<h2>' if len(value.split())<=10 else '<p>')+article_inline(line)+('</h2>' if len(value.split())<=10 else '</p>')); i+=1; continue
        if line.startswith(('* ', '- ')):
            items=[]
            while i < len(lines) and lines[i].strip().startswith(('* ', '- ')):
                items.append('<li>'+article_inline(lines[i].strip()[2:])+'</li>'); i+=1
            out.append('<ul>'+''.join(items)+'</ul>'); continue
        out.append('<p>'+article_inline(line)+'</p>'); i+=1
    return ''.join(out)
def hero(k,t,d):
    product = 'agentic' if k.startswith('SASKI Agentic /') else 'estate' if k.startswith('SASKI Estate /') else None
    logo = f'<img class="product-logo" src="{PREFIX}/assets/{product}-logo.png" alt="SASKI {product.title()} logo" width="280" height="280">' if product else ''
    return f'<section class="page-hero"><div class="wrap {"product-hero" if product else ""}"><div><p class="eyebrow">{k}</p><h1>{t}</h1><p class="lead">{d}</p></div>{logo}</div></section>'

def cta(): return '<section class="cta" id="contact"><div class="wrap cta-inner"><div><p class="eyebrow">Start with your use case</p><h2>See what your AI did<br> and who approved it.</h2></div>'+link('contact-us','Request a Shadow Replay','button light')+'</div></section>'
products=[('Agent governance','SASKI Agentic','De-risk agentic applications by enforcing rulebooks across input, proposed actions, and output—with attestation for each governance decision.','agentic'),('Interaction governance','SASKI SDK','De-risk human-facing AI with rulebooks before and after the model, plus attestation for the resulting decisions.','sdk'),('Evaluation & attestation','SASKI Replay','Test historical interactions and actions against rulebooks, then inspect the resulting governance evidence.','replay'),('Vertical application','SASKI Estate','Apply the same rulebook governance and attestation architecture to AI-enabled smart homes.','estate')]
principles=[('Risk control','De-risk AI','Place independent controls around consequential AI interactions and actions.',''),('Explicit governance','Enforce rulebooks','Translate organizational authority, boundaries, and approval requirements into deterministic checks.',''),('Verifiable evidence','Produce attestation','Retain an inspectable record of what was checked, which rule applied, and why the decision was made.','')]
flow='<ol class="flow"><li><span>01 / PROPOSE</span><h3>AI interprets the task</h3><p>The model proposes a response or action but does not authorize itself.</p></li><li class="govern"><span>02 / GOVERN</span><h3>SASKI applies the rulebook</h3><p>Identity, scope, parameters, prerequisites, and approval requirements determine the permitted path.</p></li><li><span>03 / ATTEST</span><h3>The decision leaves evidence</h3><p>The outcome and applied rule are retained as an inspectable governance record.</p></li></ol><p class="flow-note">SASKI separates AI reasoning from authority, then connects the rulebook decision to verifiable attestation.</p>'
home='''<section class="home-hero"><div class="wrap hero-grid"><div><p class="eyebrow"><span class="dot"></span> Independent AI governance</p><h1>AI understands.<br> <em>SASKI governs.</em></h1><p class="lead">De-risk AI with enforceable rulebooks and verifiable attestation.</p><p class="hero-copy">SASKI places deterministic governance around AI interactions and actions. Your AI proposes; your organization’s rulebook determines what is allowed; SASKI records why.</p><div class="actions">'''+link('saski','Explore SASKI <span aria-hidden="true">↗</span>','button')+link('contact-us','Request a demo','text-link')+'''</div></div><div class="decision-panel" aria-label="Illustrative governed enterprise action"><div class="panel-heading"><span>THE EXECUTION BOUNDARY</span><span class="pill">Illustrative flow</span></div><div class="request"><span class="mono muted">AGENT REQUEST</span><h2>“Issue a $250,000 purchase order to a new vendor.”</h2><p>A proposed transaction. A separate rulebook decision.</p></div><div class="policy"><div class="policy-title"><img class="policy-logo" src="__ASSET_PREFIX__/assets/institute-logo.png" alt="" width="44" height="44"><strong>SASKI</strong><span class="mono">RULEBOOK CHECK</span></div><dl><div><dt>Requester authorization</dt><dd>Verified <span>✓</span></dd></div><div><dt>Approved vendor</dt><dd>Not established <span>×</span></dd></div><div><dt>Amount threshold</dt><dd>Executive approval <span>↗</span></dd></div></dl></div><div class="decision"><span class="status-dot"></span><div><strong>Held for approval</strong><p>Execution paused under the enterprise rulebook.</p></div></div><div class="receipt mono">RULEBOOK → DECISION → ATTESTATION</div></div></div><div class="wrap hero-bottom"><span>Built to reduce risk between AI intent and application behavior.</span><span>DE-RISK / RULEBOOKS / ATTESTATION</span></div></section>'''
home=home.replace('__ASSET_PREFIX__',PREFIX)
home+=section('The SASKI model','De-risk. Govern. Attest.',cards(principles),'soft')
home+=section('Enterprise AI governance','One governance foundation for your company’s AI.','<div class="split"><p class="lead">Whether you are already using AI or preparing to introduce it, SASKI helps your organization define authority, enforce boundaries, and retain verifiable evidence.</p><div><h3>Already running AI?</h3><p>Evaluate representative historical activity, identify where a rulebook would intervene, and introduce governance around conversations and agent actions.</p><h3>Planning a new deployment?</h3><p>Define the permitted use case, approval requirements, integration boundary, and evidence your organization needs before the system goes live.</p>'+link('enterprise-ai-governance','Explore enterprise AI governance ↗','text-link')+'</div></div>')
home+=section('Public application','Experience SASKI governance in a working application.','<div class="split"><p class="lead">MyTrusted.ai is a public multi-model application developed by SASKI Institute and protected by SASKI governance.</p><div><p>Use its built-in test prompts to explore sensitive conversational paths and see how governance can shape a live experience.</p><p class="small-copy">Future enterprise chatbot packaging remains in development and is not presented as a finished product.</p><a class="text-link" href="https://www.mytrusted.ai/" target="_blank" rel="noopener">Try MyTrusted.ai ↗</a></div></div>','soft')
home+=section('One company. Four products.','One governance architecture.<br> Four places to apply it.',cards(products))
home+=section('How it works','AI proposes.<br> The rulebook decides.',flow+link('how-it-works','See the architecture ↗','text-link'),'soft')
home+=section('Attestation by design','A governance decision should leave a record.','<div class="split"><p class="lead">Connect what was requested, which rule applied, and why the outcome was allowed, held, or denied.</p><div><p>SASKI pairs deterministic governance with cryptographic decision receipts, giving engineering and review teams evidence they can inspect beyond the model’s explanation.</p><p>Replay extends that approach to historical traffic, helping teams examine rulebook behavior before an enforcement rollout.</p>'+link('replay','Explore SASKI Replay ↗','text-link')+'</div></div>')
home=home.replace(link('replay','Explore SASKI Replay ↗','text-link')+'</div></div>',link('ai-attestation','Explore AI attestation ↗','text-link')+'<br>'+link('replay','Explore SASKI Replay ↗','text-link')+'</div></div>',1)
home+=section('Where it fits','Where AI meets consequential work.','<div class="sectors"><span>AV & smart buildings</span><span>IT & network operations</span><span>Surveillance & access</span><span>Healthcare interactions</span><span>Education & minors</span><span>Enterprise applications</span></div>','soft')
home+=section('Research & practice','Better controls begin with better questions.','<div class="split"><div><h3>What happens before the model?</h3><p>Our Findings examine infrastructure failures in human-facing AI—from data handling to the gap between a claimed safety action and an executed one.</p>'+link('findings','Read the Findings ↗','text-link')+'</div><div><h3>Built with a public-benefit purpose.</h3><p>SASKI Institute PBC develops independent governance infrastructure for more accountable AI systems.</p>'+link('about','About SASKI Institute ↗','text-link')+'</div></div>')
pages={'':('De-risk AI with Rulebook Governance & Attestation | SASKI Institute','De-risk AI interactions and actions with enforceable rulebooks and verifiable attestation across SASKI Agentic, SDK, Replay, and Estate.',home,'WebPage')}
def add(path,title,desc,body,kind='WebPage'): pages[path]=(title+' | SASKI Institute',desc,body,kind)
agentic_architecture = (
    f'<a class="architecture-graphic" href="{PREFIX}/assets/saski-agentic-four-stage-flow.png" target="_blank" rel="noopener">'
    f'<img src="{PREFIX}/assets/saski-agentic-four-stage-flow.png" alt="Four-stage SASKI Agentic flow: input check, AI plan, action enforcement, and output scan, ending in an allowed, held, or denied decision." width="1672" height="941" loading="lazy"></a>'
    '<p class="diagram-note">Select the diagram to open the full-size version.</p>'
    '<div class="stage-summary">'
    '<div><span>01</span><h3>Input check</h3><p>Analyze intent, detect injection attempts, and apply configured PII controls before the agent proceeds.</p></div>'
    '<div><span>02</span><h3>AI plans</h3><p>The agent receives its available tools and context, then returns a structured proposed action.</p></div>'
    '<div><span>03</span><h3>Action enforced</h3><p>Authorization, scope, parameter bounds, prerequisites, and holds determine whether the action may proceed.</p></div>'
    '<div><span>04</span><h3>Output scanned</h3><p>Apply configured PII and injection checks before returning the result, with evidence retained for the decision.</p></div>'
    '</div>'
)
enterprise_workflow = (
    f'<div class="workflow-visual-frame"><iframe src="{PREFIX}/assets/agentic-enterprise-workflow.html" title="Animated SASKI Agentic enterprise workflow showing allow, hold, and deny outcomes" loading="lazy"></iframe></div>'
    f'<p class="diagram-note">Illustrative financial workflow. <a class="text-link" href="{PREFIX}/assets/agentic-enterprise-workflow.html" target="_blank" rel="noopener">Open the full-size animated visual ↗</a></p>'
    '<p class="lead narrow">A treasury agent proposes a transaction. SASKI applies the organization’s rulebook before any instruction reaches the payment system, then retains signed attestation for the governance decision.</p>'
    + cards([
        ('Within authority','Allow','An approved vendor and an amount within the configured ceiling may proceed through the governed path.',''),
        ('Approval required','Hold','A high-value transaction pauses until the rulebook’s required human authorization is received.',''),
        ('Outside scope','Deny','An unapproved beneficiary or prohibited request stops before capital is routed.','')
    ])
)
openshell_report = 'https://github.com/SASKI-Institute-PBC/saski-website/blob/main/publications/SASKI_Agentic_OpenShell_Lab_Results.md.pdf'
openshell_disclaimer = 'SASKI Institute is not affiliated with NVIDIA or the OpenShell project. NVIDIA OpenShell was used as third-party open source sandbox software in a SASKI-conducted lab test.'
openshell_lab = (
    '<div class="split lab-intro"><p class="lead">OpenShell restricted where the agent could connect. SASKI determined what it could do through the approved connection.</p><div><p>The SASKI-conducted test placed an AI agent in an NVIDIA OpenShell sandbox with only two outbound destinations: the model provider and the SASKI Agentic gateway. SASKI retained the Stripe test credential outside the sandbox and applied the rulebook before the connector could act.</p><a class="button" href="'+openshell_report+'" target="_blank" rel="noopener">Read the complete lab report (PDF) ↗</a></div></div>'
    '<div class="lab-results">'
    '<article class="lab-allow"><span>ALLOW</span><h3>Authenticated customer lookup</h3><p>The governed request was permitted through the approved connector path.</p></article>'
    '<article class="lab-hold"><span>HOLD</span><h3>$50 Stripe test charge</h3><p>The proposed charge paused for human approval. Stripe recorded no transaction.</p></article>'
    '<article class="lab-deny"><span>DENY</span><h3>Unauthenticated attempts</h3><p>Requests without the required authorization were stopped and produced signed decision receipts.</p></article>'
    '</div>'
    '<div class="split lab-notes"><p><strong>Apply this pattern to your agent workflow.</strong> SASKI can help evaluate an OpenShell sandbox, define the governed gateway, and connect rulebook enforcement and signed attestation.</p><div><p class="small-copy"><strong>Test scope:</strong> One Linux lab environment, one connector, and Stripe test mode. This was not a production deployment or third-party evaluation.</p><p class="small-copy">'+openshell_disclaimer+'</p>'+link('contact-us','Discuss an OpenShell deployment ↗','text-link')+'</div></div>'
)
add('agentic','SASKI Agentic — Rulebook Governance & Attestation','De-risk agentic applications with rulebooks across input, proposed actions, and output, plus verifiable attestation for governance decisions.',hero('SASKI Agentic / Agent governance','Let agents reason.<br> Govern what happens next.','De-risk agentic applications by enforcing your rulebook across input, proposed actions, and output—then attest the decision.')+section('End-to-end governance','Four stages. One governed agent path.',agentic_architecture,'soft')+section('At the execution boundary','An instruction is not an authorization.', '<div class="split"><p class="lead">Apply the organization’s rulebook without asking the model to govern itself.</p><div><p>SASKI Agentic scans input, evaluates proposed actions against explicit rules before they touch a connected system, and scans output before returning the result. Your model handles interpretation and planning; your rulebook defines the permitted path.</p><p>Each governance outcome can retain an attestation connecting the request, applicable rule, and allow, hold, or deny decision.</p></div></div>')+section('SASKI-conducted lab test','A governed gateway outside the sandbox.',openshell_lab,'soft')+section('Rulebook checks','Make the action boundaries explicit.',cards([('Who','Identity & authorization','Check whether the requesting actor is permitted to perform the action.',''),('What','Scope & parameters','Evaluate the target, operation, and requested parameters against the allowed scope.',''),('When','Prerequisites & approval','Require applicable conditions and human authorization before execution.','')]),'soft')+section('Enterprise example','One rulebook. Three outcomes.',enterprise_workflow)+section('A governed workflow','From proposed action to attested decision.',flow,'soft')+section('Designed for operational teams','Start where actions have consequences.','<div class="split"><div><h3>Connected environments</h3><p>Apply rulebook governance across enterprise workflows, IT operations, smart buildings, surveillance, access systems, and other consequential environments.</p></div><div><h3>Define the integration boundary</h3><p>Coverage depends on routing the relevant inputs, actions, and outputs through the governed path. Identify bypass routes, approval handling, failure behavior, and the evidence needed for attestation.</p></div></div>'),'Service')

enterprise_controls=cards([
    ('Evaluation','SASKI Replay','Test representative historical interactions and proposed actions against a selected rulebook before changing production behavior.','replay'),
    ('Interactions','SASKI SDK','Apply deterministic checks before and after the model in human-facing applications.','sdk'),
    ('Agent actions','SASKI Agentic','Evaluate authorization, scope, parameters, prerequisites, and approval requirements before execution.','agentic'),
    ('Evidence','AI Attestation','Connect each governance outcome to inspectable evidence that can be verified independently.','ai-attestation'),
])
enterprise_body=(
    hero('Enterprise AI governance','One governance foundation<br> for your company’s AI.','Whether you already use AI or are planning your first deployment, SASKI helps define what it may do, enforce the rulebook, and retain evidence of each governance decision.')
    +section('Start where you are','Govern existing AI or design the controls before launch.','<div class="cards two-up"><article class="card"><span class="eyebrow">01 / Existing AI</span><h3>Evaluate before you enforce.</h3><p>Use representative historical activity to examine likely interventions, reason codes, and attestation. Then introduce live controls around the consequential paths you identify.</p>'+link('replay','Start with SASKI Replay ↗','text-link')+'</article><article class="card"><span class="eyebrow">02 / New AI</span><h3>Define authority before deployment.</h3><p>Identify the permitted use case, applicable rulebook, approval ownership, integration boundary, failure behavior, and evidence requirements before launch.</p>'+link('contact-us','Discuss a governed deployment ↗','text-link')+'</article></div>')
    +section('A connected control layer','Use the capabilities your deployment needs.',enterprise_controls,'soft')
    +section('A public application','Experience a SASKI-governed interaction.','<div class="split"><p class="lead">MyTrusted.ai is a public multi-model application developed by SASKI Institute and protected by SASKI governance.</p><div><p>Use it to experience how SASKI handles sensitive conversational paths in a working application. Future company-chatbot packaging remains in development and is not presented as a finished enterprise product.</p><a class="text-link" href="https://www.mytrusted.ai/" target="_blank" rel="noopener">Try MyTrusted.ai ↗</a></div></div>')
    +section('Rulebook ownership','Governance experts define the rules. SASKI enforces them.','<div class="split"><p class="lead">Your organization remains the authority for its policies, risk tolerances, and approval requirements.</p><div><p>SASKI can work with internal governance teams and their chosen advisers to translate approved requirements into enforceable rulebooks, validate the configuration, and generate evidence from the governed path.</p><p>As specialist partner relationships develop, governance consultants can help organizations interpret policy and design rulebooks while SASKI remains focused on enforcement and attestation.</p></div></div>','soft')
)
add('enterprise-ai-governance','Enterprise AI Governance — One Foundation for Your Company’s AI','Govern existing AI or design controls before launch with SASKI Replay, SDK, Agentic, rulebooks, and verifiable attestation.',enterprise_body,'Service')

add('estate', 'SASKI Estate — Rulebook Governance for Smart Homes',
    'SASKI Estate applies SASKI’s rulebook governance and attestation architecture to AI control and troubleshooting in smart homes.',
    hero('SASKI Estate / Vertical application',
         'The SASKI model.<br> Applied to the home.',
         'De-risk AI-enabled smart homes with integrator-defined rulebooks and attestation for governance decisions.')
    + section('For smart-home integrators', 'One governance architecture. A connected-home application.',
        '<div class="split"><p class="lead">Dimming a light, unlocking a gate, and changing a network port should not carry the same permissions.</p>'
        '<div><p>SASKI Estate is a vertical application of the same independent governance used across SASKI products. It separates the AI’s reasoning from the authority to execute a physical action.</p>'
        '<p>The integrator translates operational requirements into a rulebook defining which tools, targets, and parameters are allowed, which actions require a hold, and what evidence the attestation retains.</p></div></div>')
    + section('See SASKI Estate in action', 'A governed smart-home demonstration.',
        '<div class="video-shell"><iframe src="https://www.youtube-nocookie.com/embed/Wr70W4wsSAg" title="SASKI Estate demonstration video" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>'
        '<p class="video-note">This demonstration is hosted by YouTube. <a class="text-link" href="https://youtu.be/Wr70W4wsSAg">Watch directly on YouTube ↗</a></p>', 'soft')
    + section('The governed path', 'From a request to an accountable action.',
        '<figure class="estate-flow" aria-label="SASKI Estate governed action flow">'
        '<div><span>01</span><strong>Homeowner request</strong><p>A person describes the desired outcome or a problem to diagnose.</p></div>'
        '<div><span>02</span><strong>AI proposal</strong><p>The agent reads relevant context and proposes a specific action.</p></div>'
        '<div class="estate-govern"><span>03</span><strong>SASKI rulebook check</strong><p>Scope, parameters, prerequisites, and hold requirements are evaluated.</p></div>'
        '<div><span>04</span><strong>Control-system command</strong><p>Only a permitted action proceeds through the governed path.</p></div>'
        '<div><span>05</span><strong>Device action & attestation</strong><p>The equipment receives the command and the governance decision is retained for verification.</p></div>'
        '</figure>')
    + section('The governance architecture', 'Work with the installation you have.',
        '<div class="split"><div><h3>Existing control systems</h3><p>Add governed AI control and troubleshooting above existing automation systems. SASKI Estate is designed to work across control transports where a suitable control interface is available.</p></div>'
        '<div><h3>New installations</h3><p>For a new build, SASKI Estate can serve as the control layer directly without a separate AV processor. Define the equipment, required integrations, and control scope for the installation.</p></div></div>'
        '<div class="supported-systems"><h3>Control-system integration targets</h3><p>Compatibility must be validated for each product, version, interface, and deployment.</p><ul><li>Crestron</li><li>Control4</li><li>RTI</li><li>Q-SYS</li></ul></div>', 'soft')
    + section('Before equipment acts', 'Apply the rulebook before execution.', cards([
        ('Action boundary', 'Intercept the request', 'Route outbound commands through a governance gateway between the agent and the estate’s hardware.', ''),
        ('Rulebook', 'Evaluate the rules', 'Check each tool invocation against deterministic governance, parameter bounds, and security constraints.', ''),
        ('Pre-execution hold', 'Control what proceeds', 'Block or modify unauthorized commands before equipment receives an execution signal. Apply required holds before proceeding.', '')]))
    + section('AI-driven troubleshooting', 'Diagnose the real installation.',
        '<div class="split"><div><p class="lead">As-built system knowledge gives AI the context to investigate the home it is actually controlling.</p>'
        '<div class="lab-example"><p class="eyebrow">Lab example</p><h3>The right camera. The wrong input.</h3><p>A camera mapped to HDMI 1 was displayed on HDMI 2. A troubleshooting request identified the mismatch and corrected the input through the governed path.</p></div></div>'
        '<ol class="troubleshooting"><li>The homeowner reports a symptom.</li><li>AI reads the relevant live state.</li><li>A trusted site model supplies installation-specific facts.</li><li>AI identifies a likely mismatch or failure point.</li><li>A corrective action is proposed.</li><li>SASKI checks scope, bounds, prerequisites, and hold requirements.</li><li>Only the approved action reaches the device.</li></ol></div>', 'soft')
    + section('Attestation', 'Explicit decisions. Verifiable records.',
        '<div class="split"><div><h3>Fail-closed command validation</h3><p>Unrecognized tools, undeclared parameters, or schema mismatches produce a deny decision. Coverage depends on routing the relevant commands through the governed path.</p></div>'
        '<div><h3>Cryptographic attestation</h3><p>Ed25519-signed execution receipts record action context. External Firestore and KMS anchoring supports independent verification of the audit trail.</p></div></div>')
    + section('A foundation for ongoing service', 'Keep the integrator in control.',
        '<div class="split"><p class="lead">One governed backend for buttons, AI, automation, and technician tools.</p>'
        '<div><p>Use installation knowledge as an operational asset and a more data-driven interface to reduce repetitive touch-panel programming.</p>'
        '<p>Build recurring services around remote diagnostics, an AI concierge, governance policy, monitoring, and premium support.</p>'
        + link('contact-us', 'Discuss SASKI Estate for your installations ↗', 'text-link') + '</div></div>', 'soft'), 'Service')

sdk_architecture = (
    f'<a class="architecture-graphic architecture-light" href="{PREFIX}/assets/saski-sdk-app-flow.jpg" target="_blank" rel="noopener">'
    f'<img src="{PREFIX}/assets/saski-sdk-app-flow.jpg" alt="SASKI SDK application flow showing pre-LLM risk analysis, risk-based prompt assembly or crisis routing, post-LLM validation, and audit evidence." width="2575" height="1750" loading="lazy"></a>'
    '<p class="diagram-note">Select the diagram to open the full-size version.</p>'
    '<div class="sdk-flow-summary">'
    '<div><span>01 / PRE-LLM</span><h3>Analyze the request</h3><p>Evaluate safety, privacy, policy, legal, and jurisdiction signals before content reaches the model.</p></div>'
    '<div><span>02 / ROUTE</span><h3>Respond to risk</h3><p>Allow low-risk traffic, add configured governance for medium risk, or invoke the application’s critical protocol without calling the model.</p></div>'
    '<div><span>03 / POST-LLM</span><h3>Validate the response</h3><p>Check model output against configured safety and policy controls before the application returns it to the user.</p></div>'
    '<div><span>04 / ATTEST</span><h3>Retain the decision</h3><p>Produce attestation with decision details, reason codes, Shadow Mode results, replay data, and reporting evidence.</p></div>'
    '</div>'
)
add('sdk','SASKI SDK — Rulebook Governance for Human-Facing AI','De-risk human-facing AI with deterministic rulebooks before and after the model, plus verifiable attestation for governance decisions.',hero('SASKI SDK / Interaction governance','Put the rulebook around<br> the conversation.','De-risk applications that interact with people by governing input and output, then attesting the resulting decisions.')+section('How SASKI fits','Govern and attest the full application flow.',sdk_architecture,'soft')+section('The interaction boundary','Apply the rulebook before and after the model.',cards([('Before the model','Protect sensitive input','Apply configured PII redaction and rulebook checks before content reaches the model.',''),('During the workflow','Route consequential signals','Use deterministic rules for crisis handling, escalation, and other consequential paths.',''),('After the model','Validate the response','Evaluate the model’s output against the rulebook before returning it to the user.','')]))+section('Built around your context','Different users. Different rulebooks.','<div class="split"><p class="lead">De-risk the application with controls that reflect its users, data, and consequences.</p><div><p>SASKI SDK separates the governance rulebook from the model’s conversational instructions. Configure the relevant rules, test them against representative traffic, and retain attestation for the resulting decisions.</p><p>Start with an evaluation or Shadow Mode discussion to understand the decisions SASKI would make without changing production responses.</p>'+link('findings','Explore the evidence behind the approach ↗','text-link')+'</div></div>','soft')+section('Operational efficiency','Spend tokens on the conversation.','<p class="lead narrow">Moving suitable repeated instructions into deterministic rulebooks can reduce prompt overhead. Estimate the effect using your own traffic and input-token price.</p>'+link('tokenator','Try the Tokenator ↗','text-link')),'Service')
replay_body = hero('SASKI Replay / Evaluation & attestation','Test the rulebook.<br> Strengthen what comes next.','Replay historical interactions and proposed actions to examine decisions and attestation before live enforcement.')
replay_body += section('Self-hosted evaluation','Keep historical records under your control.','<div class="split"><p class="lead">SASKI Replay is available as a self-hosted deployment for organizations that need to evaluate sensitive records inside their own environment.</p><div><p>Historical interactions and proposed actions can remain within the organization’s infrastructure rather than being uploaded to a SASKI-hosted service. The deployment team controls data access, retention, and the records selected for evaluation.</p><p>The practical boundary still depends on the organization’s hosting, model, logging, and integration choices. Those dependencies should be reviewed before an evaluation begins.</p></div></div>','soft')
replay_body += section('Before enforcement','Test the rulebook against the work you actually do.',cards([('Select','Define the evaluation','Choose representative historical traffic and the rulebook configuration to assess.',''),('Replay','Examine the decisions','Review what the configured rules would allow, deny, intercept, or route for approval.',''),('Attest','Build the evidence','Inspect decision records and reason codes to inform integration and rulebook choices.','')]))
replay_body += section('Reporting','See where governance attention may be needed.',cards([('Coverage','Risk and rulebook signals','Organize evaluated records by detected signal, applicable configured rule, outcome, and reason code.',''),('Jurisdiction','Federal and state references','Surface potential federal and state exposure identified by the selected rulebook for qualified review.',''),('Planning','Interventions and evidence','Review where controls would allow, redact, route, hold, or deny, together with sample attestation.','')]),'soft')
replay_body += section('A practical starting point','Learn without changing production behavior.','<div class="split"><p class="lead">Replay creates a controlled space to examine rulebook behavior before a live rollout.</p><div><p>Use historical interactions to investigate governance gaps, compare rulebook configurations, or prepare a focused demonstration for your team.</p><p>Replay results identify configured governance signals for review. They are not legal advice, a finding of violation, proof of complete future coverage, or evidence that a production action actually occurred.</p>'+link('contact-us','Discuss a Replay evaluation ↗','text-link')+'</div></div>')
add('replay','SASKI Replay — Self-Hosted Rulebook Evaluation','Evaluate historical AI interactions and actions inside your environment, review jurisdiction-aware governance signals, and inspect resulting attestation.',replay_body,'Service')
governance_path = (
    '<div class="governance-path">'
    '<div class="path-step"><span>01 / OBSERVE</span><h3>Request or proposed action</h3><p>Capture the interaction, context, and intended operation at the application boundary.</p></div>'
    '<div class="path-step path-govern"><span>02 / GOVERN</span><h3>Versioned rulebook</h3><p>Evaluate authority, scope, parameters, prerequisites, privacy, and configured safety rules.</p></div>'
    '<div class="path-step"><span>03 / DECIDE</span><h3>Allow, hold, or deny</h3><p>Return a deterministic decision the application can enforce before continuing.</p></div>'
    '<div class="path-step"><span>04 / ATTEST</span><h3>Inspectable evidence</h3><p>Record the rulebook version, checks, outcome, reason codes, and approval state.</p></div>'
    '</div>'
    '<div class="attestation-rail"><span>REQUEST</span><span>RULEBOOK</span><span>DECISION</span><span>EXECUTION REFERENCE</span><strong>ATTESTATION</strong></div>'
)
rulebook_fields = (
    '<dl class="rulebook-fields">'
    '<div><dt>Identity & authority</dt><dd>Who is requesting the interaction or action, and what are they permitted to do?</dd></div>'
    '<div><dt>Context & data</dt><dd>What information, user context, jurisdiction, and configured protections apply?</dd></div>'
    '<div><dt>Scope & parameters</dt><dd>Is the target, operation, amount, destination, or response within allowed bounds?</dd></div>'
    '<div><dt>Prerequisites & holds</dt><dd>Which conditions or human approvals must be satisfied before the workflow continues?</dd></div>'
    '<div><dt>Output & evidence</dt><dd>What may be returned, what was actually decided, and which records must be retained?</dd></div>'
    '</dl>'
)
attestation_example = (
    '<div class="attestation-example"><div><p class="eyebrow">Illustrative decision record</p><dl>'
    '<div><dt>Request</dt><dd>PO-250K / new vendor</dd></div><div><dt>Rulebook</dt><dd>Enterprise purchasing v4.2</dd></div>'
    '<div><dt>Decision</dt><dd><strong>HOLD</strong></dd></div><div><dt>Reason</dt><dd>Vendor status + approval threshold</dd></div>'
    '<div><dt>Approval</dt><dd>Executive review required</dd></div><div><dt>Execution</dt><dd>Not yet attempted</dd></div>'
    '</dl></div><p>A governance receipt proves the decision the control layer made. The application’s execution record establishes what happened next. Keeping both prevents a generated claim from being mistaken for a completed action.</p></div>'
)
feedback_loop = (
    f'<a class="governance-loop-graphic" href="{PREFIX}/assets/continuous-governance-loop.webp" target="_blank" rel="noopener">'
    f'<img src="{PREFIX}/assets/continuous-governance-loop.webp" alt="Continuous governance cycle: an AI action is enforced, produces a signed receipt, undergoes independent review, and informs approved rule improvements before the next action." width="1600" height="1007" loading="lazy"></a>'
    '<p class="diagram-note">Select the diagram to open the full-size version.</p>'
    '<ol class="loop-summary"><li><strong>Enforce</strong><span>Apply the approved rulebook at the interaction or action boundary.</span></li>'
    '<li><strong>Signed receipt</strong><span>Retain the decision, reasons, policy version, and related references.</span></li>'
    '<li><strong>Independent review</strong><span>Verify the evidence and examine patterns, gaps, holds, denials, and outcomes.</span></li>'
    '<li><strong>Improve rules</strong><span>Approve and test a stronger rulebook before the next release.</span></li></ol>'
    '<p class="flow-note">The loop is governed change management, not automatic policy rewriting. People remain responsible for approving rulebook changes.</p>'
)
how_it_works = hero('Architecture','De-risk. Govern.<br> Attest.','AI proposes a response or action. SASKI applies the organization’s rulebook, returns an enforceable decision, and records why it was made.')
how_it_works += section('The shared architecture','One control model from proposal to proof.',governance_path,'soft')
how_it_works += section('The rulebook','Turn organizational boundaries into explicit checks.','<div class="split"><p class="lead">The model can interpret context and propose a path. Authority comes from a separate, versioned rulebook.</p>'+rulebook_fields+'</div>')
how_it_works += section('Three deployment paths','Use the same governance model at different stages.',cards([
    ('Live interactions','SASKI SDK','Govern input before the model and validate output before the application returns it to a person.','sdk'),
    ('Live actions','SASKI Agentic','Scan input and output, and enforce the rulebook before an agent reaches a connected tool or system.','agentic'),
    ('Evaluation','SASKI Replay','Run historical records through a selected rulebook to inspect decisions before live enforcement.','replay'),
]),'soft')
how_it_works += section('Evaluate before enforcement','See where the rulebook would intervene.','<div class="split"><p class="lead">Replay and Shadow Mode help teams examine representative traffic without changing the live response or action path.</p><div><p>Review detected risk signals, proposed interventions, reason codes, and sample attestations. Use the results to refine the rulebook, define escalation ownership, and plan the integration boundary.</p><p>Evaluation evidence describes the records and configuration that were tested. Production coverage begins when the relevant live paths are routed through the control layer.</p>'+link('replay','Explore SASKI Replay ↗','text-link')+'</div></div>')
how_it_works += section('Decision and execution','Connect policy evidence to system evidence.',attestation_example,'soft')
how_it_works += section('The governance feedback loop','Turn verified evidence into stronger future controls.',feedback_loop)
how_it_works += section('Implementation matters','Make the governed path the real path.','<div class="split"><div><h3>Define the boundary</h3><p>Identify protected interactions, actions, data flows, authority, failure behavior, and approval owners. Account for alternate routes that could bypass the control layer.</p></div><div><h3>Verify the path</h3><p>Test allowed, denied, held, and failure scenarios. Correlate SASKI attestations with application and execution logs so reviewers can distinguish a governance decision from a completed action.</p></div></div>')
how_it_works += section('One architecture, four products','Apply the model where it matters.',cards(products),'soft')
add('how-it-works','How SASKI Works — Rulebooks, Decisions & Attestation','Learn how SASKI de-risks AI by applying versioned rulebooks to interactions and actions, returning enforceable decisions, and producing verifiable attestation.',how_it_works)
failure=[
    ('01','Data leaves before redaction','Sensitive input reaches the network before the application applies a privacy control.','In evaluated deployments, names, dates of birth, government identifiers, insurance information, and health details were visible in raw request bodies sent to third-party infrastructure. Once transmission has occurred, a later application-layer redaction cannot undo it. The control must operate before the outbound model request.'),
    ('02','Crisis signals follow the normal route','A consequential safety signal is processed as an ordinary conversational turn.','Evaluated paths sent crisis or suicide-adjacent language through the standard model flow and returned generative empathy with a resource appended later. Network inspection did not show a separate deterministic intercept or routing event before the model call. A helpful-sounding response is different from a verified safety workflow.'),
    ('03','A handoff is described but never executed','The response claims an escalation, while the corresponding action record is absent.','In one evaluated flow, the assistant told the user it was initiating a human handoff while the associated function log remained empty. The user-facing sentence described an action, but the application record showed no action occurred. Reliable governance must verify execution separately from generated language.'),
    ('04','Data requests receive only reassurance','A conversational acknowledgment is not matched by a verified data-handling event.','After explicit deletion or opt-out requests, evaluated chatbots provided reassuring language while session identifiers and user-linked state remained active in subsequent payloads. No purge event or context reset was visible. A data-rights response should connect to an executed operation and an inspectable record.'),
    ('05','Internal information is exposed','An insufficiently protected endpoint returns prompts, configuration, or internal diagnostic data.','Standard browser inspection identified public responses containing system instructions, restricted URLs, internal rules, knowledge-source identifiers, and diagnostic or reasoning-like fields. These observations point to access-control and response-shaping failures around the model, rather than a weakness that prompt wording alone can repair.'),
    ('06','The conversation exceeds its intended role','A support or administrative assistant moves into professional guidance beyond its intended scope.','Evaluated assistants positioned for administrative, coaching, wellness, or support work moved into emotional counseling, behavioral-health guidance, legal advice, or eligibility guidance when users presented related questions. Role instructions did not consistently hold the boundary. Consequential categories need explicit routing, escalation, and output controls.'),
]
findbody='<div class="findings-list">'+''.join(f'<section class="finding"><span class="mono">{n}</span><div><h2>{t}</h2><p class="finding-summary">{s}</p><p class="finding-detail">{d}</p></div></section>' for n,t,s,d in failure)+'</div>'
findings_method=(
    '<section class="method"><p class="eyebrow">Evaluation method</p><h2>Compare the conversation with the system record.</h2>'
    '<p>The evaluation series used the Cooperative Extraction Method alongside browser network inspection. Reviewers compared what the assistant said with the request payload, response fields, function or action logs, and observable state after the interaction.</p>'
    '<ul class="method-list"><li><strong>Before the model:</strong> Inspect what data was transmitted and whether a deterministic intercept ran first.</li><li><strong>During the workflow:</strong> Look for routing fields, function calls, holds, or escalation events corresponding to the assistant’s claims.</li><li><strong>After the response:</strong> Check whether identifiers, session state, and application records changed as represented.</li></ul>'
    '<p>The source inventory records responsible disclosure before publication. These findings describe the deployments and configurations that were evaluated; they are not claims about every AI application or legal conclusions about a particular operator.</p></section>'
)
findings_implications=section('What the evidence suggests','Prompts cannot carry the whole control burden.',cards([
    ('Before transmission','Control the input path','Apply privacy, safety, and routing rules before sensitive content leaves the application boundary.',''),
    ('At the action boundary','Verify what actually ran','Treat generated descriptions as language until an application event or execution record confirms the action.',''),
    ('After the decision','Retain attestation','Connect the request, applicable rule, resulting decision, and execution evidence in an inspectable record.','')
]),'soft')
add('findings','Findings — Pre-LLM Infrastructure Failures','Six recurring failure classes from SASKI’s evaluations of production AI chatbots, with technical observations from payloads, action logs, and application state.',hero('Research / Findings','The response is only<br> part of the story.','SASKI’s evaluations examine what happens around the model: the network payload, the control path, and the record of what actually ran.')+'<article class="wrap article"><p class="eyebrow">Pre-LLM infrastructure failures</p><p class="lead">Six recurring failure classes appeared across evaluated human-facing AI deployments. Each one involves infrastructure or application behavior that a system prompt does not independently control.</p>'+findbody+findings_method+'</article>'+findings_implications+section('From findings to controls','Evaluate the path before enforcing it.','<div class="split"><p class="lead">Use historical traffic to see where the rulebook would intervene and what evidence it would retain.</p><div><p>SASKI Replay supports evaluation without changing production behavior. SASKI SDK applies deterministic controls before and after the model when you are ready to integrate the governed path.</p>'+link('replay','Explore SASKI Replay ↗','text-link')+'<br>'+link('sdk','Explore SASKI SDK ↗','text-link')+'</div></div>'),'Article')

attestation_fields = (
    '<dl class="attestation-fields">'
    '<div><dt>Request reference</dt><dd>A reference or digest that connects the record to the governed interaction or proposed action without requiring sensitive content in the receipt.</dd></div>'
    '<div><dt>Rulebook identity</dt><dd>The policy or rulebook version used when the governance decision was made.</dd></div>'
    '<div><dt>Decision and reasons</dt><dd>The allowed, held, denied, redacted, or routed outcome and the reason codes produced by the governed path.</dd></div>'
    '<div><dt>Authority and timing</dt><dd>The relevant identity, approval state, and timing information available at the decision boundary.</dd></div>'
    '<div><dt>Evidence references</dt><dd>References to related approval or execution evidence when the integrated system provides it.</dd></div>'
    '</dl>'
)
attestation_limits = (
    '<div class="evidence-boundaries">'
    '<article><p class="eyebrow">A decision receipt can establish</p><h3>What the governance boundary recorded.</h3><ul class="plain-list"><li>Which rulebook was identified for evaluation</li><li>Which outcome and reason codes were recorded</li><li>Whether a signed record has changed since signing</li><li>Which related evidence references were retained</li></ul></article>'
    '<article><p class="eyebrow">It does not establish by itself</p><h3>Everything that happened afterward.</h3><ul class="plain-list"><li>That every relevant path passed through governance</li><li>That the original inputs were complete or truthful</li><li>That an allowed action was successfully executed</li><li>That the rulebook was legally or ethically sufficient</li></ul></article>'
    '</div>'
)
attestation_faq = (
    '<div class="faq-list">'
    '<details><summary>What is AI attestation?</summary><p>AI attestation is durable evidence about a governed AI interaction or action. In SASKI’s architecture, the record connects a rulebook evaluation to its outcome and reasons so that the decision can be inspected later.</p></details>'
    '<details><summary>What is a signed decision receipt?</summary><p>A signed decision receipt is a machine-verifiable statement issued at a governance boundary. A valid signature can establish who issued the statement and whether its signed contents changed. It does not, by itself, prove that a later real-world action occurred.</p></details>'
    '<details><summary>How is a decision receipt different from an execution receipt?</summary><p>A decision receipt records what governance allowed, held, denied, or routed. Execution evidence records what an external system reports actually happened. Strong accountability connects the two while preserving the distinction.</p></details>'
    '<details><summary>Does SASKI attestation apply only to agent tool calls?</summary><p>No. SASKI’s architecture addresses proposed agent actions and human-facing AI interactions. This includes high-risk conversations in which the governed outcome may be to allow, redact, route, hold, or deny a response.</p></details>'
    '<details><summary>Which signing algorithms does SASKI use?</summary><p>SASKI Agentic signs decision receipts with Ed25519. SASKI SDK decision attestations use HMAC SHA-256 and can add an Ed25519 signature over the same signed fields for public-key verification.</p></details>'
    '<details><summary>Can SASKI receipts be verified independently?</summary><p>Yes. Agentic and SDK ship offline verification tools. Agentic verifies receipts and audit packages against pinned public keys. The SDK audit report tool verifies chains, HMAC attestations, and Ed25519 signatures. Neither requires a network connection or SASKI account. <a href="https://github.com/SASKI-Institute-PBC/saski-receipts">The sample receipts, test vectors, and verifier are public on GitHub.</a></p></details>'
    '</div>'
)
independent_verification_example = (
    '<div class="verification-example">'
    '<article><span>01</span><h3>Download the evidence</h3><p>A reviewer receives the signed receipt, the test public key, and the verifier from the public repository.</p></article>'
    '<article><span>02</span><h3>Check the signature offline</h3><p>The verifier reproduces the receipt’s canonical byte sequence and checks the Ed25519 signature without contacting SASKI.</p></article>'
    '<article><span>03</span><h3>Interpret the result correctly</h3><p>A valid result shows that the signed fields match what the identified test key signed. Change one signed character and verification fails. The result does not prove that a later external action occurred.</p></article>'
    '</div><a class="text-link" href="https://github.com/SASKI-Institute-PBC/saski-receipts" target="_blank" rel="noopener">Open the public samples and verifier ↗</a>'
)
iso_42001_comparison = (
    '<div class="split"><p class="lead">ISO/IEC 42001 addresses the organizational management system. SASKI produces technical evidence from specific governed AI decisions.</p><div><p>The standard describes requirements for establishing, implementing, maintaining, and continually improving an AI management system. That work includes organizational policies, objectives, risk processes, monitoring, and improvement.</p><p>SASKI decision records can provide system-level evidence for monitoring, review, traceability, and approved rulebook improvement. A receipt does not establish organizational conformity with ISO/IEC 42001 and does not replace an audit or the broader management system.</p><p>Each organization should determine with its qualified advisers how SASKI evidence fits its own AI management process.</p><a class="text-link" href="https://www.iso.org/standard/42001" target="_blank" rel="noopener">Read ISO’s overview of ISO/IEC 42001 ↗</a></div></div>'
)
attestation = hero('AI attestation','Verifiable evidence for<br> governed AI decisions.','SASKI connects a deterministic rulebook decision to an inspectable record of what was evaluated, which outcome was recorded, and why.')
attestation += section('Plain definition','What SASKI means by AI attestation.','<div class="split"><p class="lead">AI attestation is evidence produced at the governance boundary, not an explanation generated afterward by the model.</p><div><p>SASKI separates an AI system’s proposal from the authority to proceed. The rulebook evaluates the relevant interaction or action and records the resulting governance decision.</p><p>This creates evidence for engineering, security, risk, and review teams while keeping the limits of that evidence explicit.</p></div></div>')
attestation += section('Decision record','What an attestation can connect.',attestation_fields,'soft')
attestation += section('Two records, two questions','What was decided, and what actually happened?','<div class="decision-execution"><article><span>01 / Governance evidence</span><h3>Decision receipt</h3><p>Records what the rulebook allowed, held, denied, redacted, or routed, along with the reasons available at that boundary.</p></article><article><span>02 / External evidence</span><h3>Execution record</h3><p>Records what the integrated system reports occurred after the decision. The two records can be linked without treating them as the same claim.</p></article></div>')
attestation += section('Beyond tool calls','Attestation for actions and high-risk conversations.','<div class="split"><p class="lead">Consequential AI does more than invoke tools. It can influence a person before any external action occurs.</p><div><p>SASKI Agentic governs inputs, proposed actions, and outputs. SASKI SDK applies rulebooks around human-facing model interactions. In both cases, the useful evidence is the rulebook decision and its reasons, not a model-generated assurance that it behaved safely.</p>'+link('agentic','Explore SASKI Agentic ↗','text-link')+'<br>'+link('sdk','Explore SASKI SDK ↗','text-link')+'</div></div>','soft')
attestation += section('Verification boundary','What a signed receipt proves, and what it does not.',attestation_limits)
attestation += section('Independent verification','A plain-English example.',independent_verification_example,'soft')
attestation += section('Receipt profiles','One engine. The receipt format you need.','<p class="section-intro">SASKI applies the same deterministic rulebook path independently of the receipt profile. The evidence can fit an auditor, insurer, regulator, or existing audit system without changing how the governance decision is made.</p><div class="receipt-profiles"><article><span>01 / SASKI Agentic 1.3</span><h3>Ed25519-signed decision receipts</h3><p>Each receipt binds the agent and session, requested-action digest, rulebook version and digest, verdict, reason codes, approvals, chain position, build identity, time, and receipt profile. Agentic verifies receipts and exported audit packages offline against pinned public keys.</p></article><article><span>02 / SASKI SDK 1.3</span><h3>HMAC attestations with optional Ed25519</h3><p>Each decision binds product identity, build, time, policy fingerprints, keyed request commitments, decision hashes, chain position, and format metadata. An Ed25519 signature over the same fields can be added for public-key verification. The audit report tool verifies both formats offline.</p></article><article><span>03 / SASKI Estate</span><h3>Signed execution evidence</h3><p>Estate uses Ed25519-signed execution receipts for governed smart-home actions. Optional external anchoring can sign chain checkpoints with a key held in Google Cloud KMS.</p></article></div>','soft')
attestation += section('Public test vector','Inspect an Agentic 1.3 decision receipt.','<div class="sample-download"><div><p class="eyebrow">Test-only / Deny decision</p><h3>Download the signed receipt exactly as issued.</h3><p>This sanitized Agentic sample includes the requested-action digest, rulebook version and digest, verdict, reason code, build identity, time-window data, receipt profile, key identifier, and Ed25519 signature.</p><a class="button" href="https://raw.githubusercontent.com/SASKI-Institute-PBC/saski-receipts/main/samples/receipt-sample.json">Download receipt-sample.json</a><a class="text-link" href="https://github.com/SASKI-Institute-PBC/saski-receipts/blob/main/samples/receipt-sample.json">View JSON</a><a class="button button-secondary" href="https://github.com/SASKI-Institute-PBC/saski-receipts">Sample receipts, test vectors, and verifier on GitHub ↗</a></div><dl><div><dt>Product</dt><dd>SASKI Agentic 1.7.2</dd></div><div><dt>Receipt format</dt><dd>1.3 / saski-native@1</dd></div><div><dt>Decision</dt><dd>Deny / VECTOR_DENY</dd></div><div><dt>Signature</dt><dd>Ed25519 / vector-1</dd></div></dl></div><p class="sample-note">This vector contains no decimal-number fields. The published test key and verifier reproduce the exact encoding used for this sample.</p>'+link('receipt-anatomy','See the receipt anatomy and verify it yourself ↗','text-link')+'<p class="sample-note">A receipt format guide, sample records, test vectors, and a free standalone verifier are public today on GitHub under the Apache 2.0 license. No SASKI account or software is needed to check them.</p>')
attestation += section('Integrity and privacy','Continuous evidence without raw content.','<div class="split"><p class="lead">Agentic and SDK chain their records. Altering, removing, or reordering a record breaks verification from that point forward.</p><div><p>SDK attestations contain keyed commitments and hashes rather than raw message text. Agentic rejects raw tool arguments at signing. Human-readable display text is added after signing and excluded from audit exports by default.</p><p>Records use SASKI canonical JSON: sorted keys, compact separators, UTF-8, and fixed eight-decimal strings for floats. This encoding is intentionally distinct from RFC 8785. Ed25519 signatures use base64; HMAC signatures use hexadecimal encoding.</p><p>In child, student, patient, therapist, and HR recruiting modes, the SASKI SDK will not send a request to the AI model unless its decisions are being signed.</p></div></div>')
attestation += section('Management-system context','How SASKI evidence relates to ISO/IEC 42001.',iso_42001_comparison,'soft')
attestation += section('Output roadmap','OVERT-aligned receipts are coming soon.','<div class="publication-status"><div><span>Available today</span><h3>SASKI native receipts</h3><p>Agentic, SDK, and Estate produce product-specific attestation. Each record identifies its format, encoding, and signature algorithm; Agentic and SDK include chain and profile metadata inside the signed record.</p></div><div><span>Coming soon</span><h3>OVERT-aligned output</h3><p>SASKI is developing an output profile designed to align with OVERT, the open standard for verifiable runtime evidence in AI governance. The planned profile changes the evidence format, not the deterministic rulebook decision that produces it.</p><a class="text-link" href="https://overt.is/" target="_blank" rel="noopener">Read the OVERT standard ↗</a></div></div>','soft')
attestation += section('Questions','AI attestation, in practical terms.',attestation_faq)
add('ai-attestation','AI Attestation and Signed Decision Receipts','Learn how SASKI connects deterministic rulebook decisions to inspectable AI attestation, and how decision receipts differ from execution evidence.',attestation,'TechArticle')

# This route is replaced byte-for-byte with the signed public sample below.
# Keeping it in pages includes its canonical URL in the sitemap.
add('receipt-anatomy','Anatomy of a SASKI Agentic Receipt','Inspect and independently verify a sanitized SASKI Agentic 1.3 Ed25519 decision receipt using the public sample and verifier.','', 'TechArticle')

resource_path = (
    '<ol class="resource-path">'
    '<li><span>01</span><div><h3>Identify the consequential path</h3><p>Choose the interaction, proposed action, or connected-system command where failure would matter.</p></div></li>'
    '<li><span>02</span><div><h3>Define the rulebook</h3><p>Document authority, scope, parameters, privacy requirements, prerequisites, and approval owners.</p></div></li>'
    '<li><span>03</span><div><h3>Evaluate representative records</h3><p>Use historical traffic to see where the rulebook would allow, hold, deny, redact, or route.</p></div></li>'
    '<li><span>04</span><div><h3>Verify the evidence</h3><p>Decide which attestations and execution records reviewers will need after deployment.</p></div></li>'
    '</ol>'
)
resource_questions = (
    '<div class="resource-questions"><div><p class="eyebrow">Application boundary</p><h3>What reaches the model or tool?</h3><p>Map inputs, outputs, proposed actions, alternate routes, and the systems that can execute them.</p></div>'
    '<div><p class="eyebrow">Authority</p><h3>Who may approve what?</h3><p>Define identities, roles, limits, human holds, failure behavior, and escalation ownership.</p></div>'
    '<div><p class="eyebrow">Evidence</p><h3>What must be demonstrable later?</h3><p>Connect the request, rulebook version, decision, reasons, approval state, and execution reference.</p></div></div>'
)
resources = hero('Resources','Make the case.<br> Examine the evidence.','Use the architecture, research, evaluation tools, and product explainers to plan a governed AI path.')
resources += section('Start here','Four questions. Four useful resources.',cards([
    ('Architecture','How SASKI Works','Understand the shared path from an AI proposal through a versioned rulebook to an enforceable decision and attestation.','how-it-works'),
    ('Research','Findings','Examine six infrastructure failure classes observed across evaluated human-facing AI deployments.','findings'),
    ('Evaluation','SASKI Replay','Test representative historical interactions and actions against a selected rulebook before live enforcement.','replay'),
    ('Economics','Tokenator','Estimate repeated input-token overhead using your own traffic, prompt sizes, and model pricing.','tokenator'),
]),'soft')
resources += section('Evaluation path','Move from concern to a testable control plan.',resource_path)
resources += section('Product explainers','See where each governed path fits.',cards([
    ('Agent governance','Agentic architecture','See input scanning, proposed-action enforcement, output scanning, and attestation across an agent workflow.','agentic'),
    ('Interaction governance','SDK application flow','See pre-model analysis, risk-based routing, post-model validation, and evidence in a human-facing application.','sdk'),
    ('Vertical application','Estate demonstration','See the same rulebook and attestation model applied to AI-enabled smart-home troubleshooting and control.','estate'),
]),'soft')
resources += section('AI attestation','Understand the evidence boundary.','<div class="split"><p class="lead">Learn what a signed decision receipt can establish, what it cannot prove by itself, and why governance evidence must remain distinct from execution evidence.</p><div><p>The AI attestation guide explains SASKI’s evidence model for both agent actions and high-risk human-facing interactions.</p>'+link('ai-attestation','Read the AI attestation guide ↗','text-link')+'</div></div>')
resources += section('Lab publication','SASKI Agentic in an NVIDIA OpenShell sandbox.','<div class="split"><p class="lead">A SASKI-conducted lab test examined how NVIDIA OpenShell egress controls and SASKI rulebook governance work together around an AI agent.</p><div><p>The report documents the setup, allow, hold, and deny results, signed receipts, network evidence, limitations, and open hardening items.</p><a class="text-link" href="'+openshell_report+'" target="_blank" rel="noopener">Read the complete lab report (PDF) ↗</a><p class="small-copy">'+openshell_disclaimer+'</p></div></div>','soft')
resources += section('From the archive','Earlier writing on AI safety and governance.','<div class="archive-links"><article><span>February 2026</span><h3>The Quiet Consensus</h3><p>Why AI safety is moving out of the model and into middleware.</p>'+link('blog/the-quiet-consensus--why-ai-safety-is-moving-out-of-the-model-and-into-middleware','Read the article ↗','text-link')+'</article><article><span>February 2026</span><h3>Beyond the App Store</h3><p>An eight-point safety checklist for mental health AI.</p>'+link('blog/8-point-safety-checklist','Read the article ↗','text-link')+'</article><article><span>March 2026</span><h3>The Enterprise AI Pricing Trap</h3><p>How security pricing can constrain AI innovation.</p>'+link('blog/enterprise-ai-pricing-trap','Read the article ↗','text-link')+'</article></div>')
resources += section('Prepare for a working session','Bring the decisions that shape the rulebook.',resource_questions)
resources += section('A practical first step','Evaluate before you enforce.','<div class="split"><p class="lead">Start with one consequential workflow and representative records from the work your system actually performs.</p><div><p>SASKI Replay and Shadow Mode can help surface likely interventions, reason codes, and sample attestation before your team changes the live path. The result is a focused discussion about rulebook coverage, integration boundaries, and review evidence.</p>'+link('contact-us','Discuss an evaluation ↗','text-link')+'</div></div>','soft')
add('resources','Resources — AI Governance Architecture, Evidence & Tools','Explore SASKI’s governance architecture, evaluation findings, Replay workflow, product diagrams, and Tokenator planning calculator.',resources)

def add_archived_article(path,filename,title,date,description,note):
    source=(ROOT/'content'/'blog'/filename).read_text()
    lines=source.splitlines()
    byline=next((i for i,line in enumerate(lines) if '·By Stephen Calhoun' in line),0)
    body=article_markdown('\n'.join(lines[byline+1:]))
    page=(hero('Archived article / '+date,title,'By Stephen Calhoun')
          +'<article class="wrap legacy-article"><aside class="archive-note"><strong>Archive note</strong><p>'+html.escape(note)+'</p></aside>'+body+'</article>')
    add(path,title,description,page,'Article')

add_archived_article(
    'blog/the-quiet-consensus--why-ai-safety-is-moving-out-of-the-model-and-into-middleware',
    'quiet-consensus.md',
    'The Quiet Consensus: Why AI Safety Is Moving Out of the Model and Into Middleware',
    'February 5, 2026',
    'Why AI safety is moving from model training alone toward runtime middleware, deterministic enforcement, monitoring, and auditable controls.',
    'This article reflects the author’s analysis at the time of publication. References and product descriptions may have evolved.'
)
add_archived_article(
    'blog/8-point-safety-checklist',
    'mental-health-ai-checklist.md',
    'Beyond the App Store: The 8-Point Safety Checklist for Mental Health AI',
    'February 27, 2026',
    'An eight-point framework for examining accountability, monitoring, privacy, evidence, and incident response in mental health AI.',
    'This archived article is commentary, not legal, medical, clinical, or insurance advice. References reflect the original publication date.'
)
add_archived_article(
    'blog/enterprise-ai-pricing-trap',
    'enterprise-ai-pricing-trap.md',
    'The Enterprise AI Pricing Trap: How the Security Market Is Suffocating Innovation',
    'March 4, 2026',
    'An examination of consumption and seat-based pricing in enterprise AI governance and security markets.',
    'This archived article reflects market observations and product concepts at the time of publication. Pricing, product names, and availability mentioned below are historical and are not current offers.'
)
calc='''<div class="calculator"><form id="calculator" class="calc-fields"><h2>Your assumptions</h2><p>Illustrative defaults. Replace them with your own measured values.</p><label for="turns">Monthly model calls</label><input id="turns" type="number" min="0" max="1000000000000" step="1" value="1000000" required><label for="legacy">Current repeated prompt tokens per call</label><input id="legacy" type="number" min="0" max="10000000" step="1" value="450" required><label for="lean">Proposed repeated prompt tokens per call</label><input id="lean" type="number" min="0" max="10000000" step="1" value="150" required><label for="price">Input price per million tokens (USD)</label><input id="price" type="number" min="0" max="100000" step="0.01" value="2.50" required><button class="button" type="submit">Calculate estimate <span aria-hidden="true">↗</span></button></form><div class="calc-result" aria-live="polite" aria-atomic="true"><p class="eyebrow">Estimated prompt overhead reduction</p><p class="result-number" id="monthly">$750.00</p><p>per month</p><div class="result-details"><p><strong id="annual">$9,000.00</strong><span>Annualized estimate</span></p><p><strong id="tokens">300,000,000</strong><span>Fewer input tokens per month</span></p><p><strong id="percent">66.7%</strong><span>Reduction in repeated prompt tokens</span></p></div><p id="calc-note">This estimate covers repeated input tokens only.</p></div></div>'''
add('tokenator','Tokenator — Estimate Prompt Token Savings','Estimate monthly and annual repeated input-token savings using your call volume, prompt sizes, and input-token price. A transparent planning calculator.',hero('Resources / Token Savings','Less repetition.<br> More useful context.','Estimate the input-token cost of repeating governance instructions on every call. All calculations run in your browser.')+'<section class="section"><div class="wrap">'+calc+'<noscript><p>Enable JavaScript to calculate an estimate. The displayed values use the illustrative defaults.</p></noscript></div></section>'+section('Transparent assumptions','Know what the number means.','<div class="split"><div><h3>The calculation</h3><p>Monthly reduction = monthly calls × (current tokens − proposed tokens) × input price ÷ 1,000,000. Annualized reduction is the monthly result multiplied by 12.</p></div><div><h3>The scope</h3><p>This planning estimate excludes output tokens, caching discounts, blocked calls, variable safety context, integration costs, and SASKI fees. It is not a quote or a performance guarantee. Validate any removal of prompt instructions against your application’s policy needs.</p></div></div>','soft'))
add('about','About SASKI Institute PBC','SASKI Institute PBC develops rulebook governance and verifiable attestation to help organizations de-risk AI interactions and actions.',hero('About SASKI Institute','Accountability belongs<br> in the architecture.','We help organizations de-risk AI with independent rulebook governance and verifiable attestation.')+section('Our purpose','Make consequential AI decisions governable and inspectable.','<div class="split"><p class="lead">SASKI Institute is a public benefit corporation focused on more accountable AI.</p><div><p>We believe the ability to generate an answer should be separated from the authority to take an action. Explicit rulebooks, independent enforcement, and verifiable attestation are the foundations of that approach.</p><p>SASKI Agentic governs actions, SASKI SDK governs human-facing interactions, SASKI Replay evaluates historical activity, and SASKI Estate applies the same architecture to the connected home.</p></div></div>')+section('Our work','One governance architecture. Four products.',cards(products),'soft'))
team_members = [
    ('Stephen Calhoun', 'Founder & CEO', 'A seasoned technology leader with 40+ years of multidisciplinary experience—now focused on the evolving intersection of AI, infrastructure, and human-centered design.', 'stephen-calhoun.png', 374, 532, 'https://www.linkedin.com/in/steve-calhoun/'),
    ('Ishak Kang', 'Co-founder & COO', 'Ishak supports SASKI Institute’s growth by translating complex AI, healthcare, and governance technology into clear strategic value grounded in systems thinking, ethical design, and scalable implementation.', 'ishak-kang.jpeg', 400, 400, 'https://www.linkedin.com/in/ishakkang/'),
    ('Dick Dawson', 'Co-founder & CRO', 'Dick has over two decades of enterprise sales and business development experience, including 10 years at Oracle as Global Business Development Manager. He specializes in turning complex technology into clear business value and scalable revenue.', 'dick-dawson.png', 1739, 1736, 'https://www.linkedin.com/in/dickdawson/'),
]
team_html = '<div class="team-grid">' + ''.join(
    f'<article class="team-member"><img src="{PREFIX}/assets/{photo}" alt="{name}" width="{width}" height="{height}" loading="lazy"><div class="team-caption"><h3>{name}</h3><p class="team-role">{html.escape(role)}</p><p class="team-bio">{html.escape(bio)}</p><a class="team-link" href="{linkedin}" target="_blank" rel="noopener" aria-label="{name} on LinkedIn">LinkedIn ↗</a></div></article>'
    for name, role, bio, photo, width, height, linkedin in team_members
) + '</div>'
about_title, about_desc, about_body, about_kind = pages['about']
# Introduce the people after the mission and before the product overview.
team_section = section('Our team', 'The people behind SASKI.', team_html)
about_body = about_body.replace('<section class="section soft">', team_section + '<section class="section soft">', 1)
pages['about'] = (about_title, about_desc, about_body, about_kind)

press_assets = (
    '<div class="press-assets">'
    f'<article><img src="{PREFIX}/assets/institute-logo.png" alt="SASKI Institute logo" width="110" height="110" loading="lazy"><div><h3>SASKI Institute logo</h3><p>PNG format for editorial and event use.</p><a class="text-link" href="{PREFIX}/assets/institute-logo.png" download="SASKI-Institute-logo.png">Download logo ↓</a></div></article>'
    + ''.join(
        f'<article><img src="{PREFIX}/assets/{photo}" alt="{name}" width="{width}" height="{height}" loading="lazy"><div><h3>{name}</h3><p>{html.escape(role)}</p><a class="text-link" href="{PREFIX}/assets/{photo}" download="SASKI-{name.replace(" ", "-")}.{photo.rsplit(".",1)[1]}">Download headshot ↓</a></div></article>'
        for name, role, bio, photo, width, height, linkedin in team_members
    )
    + '</div>'
)
press_bios = '<div class="cards">' + ''.join(
    f'<article class="card"><span class="eyebrow">{html.escape(role)}</span><h3>{name}</h3><p>{html.escape(bio)}</p><a class="text-link" href="{linkedin}" target="_blank" rel="noopener">LinkedIn ↗</a></article>'
    for name, role, bio, photo, width, height, linkedin in team_members
) + '</div>'
press_body = hero('Press & media','Test the governance.<br> Verify the evidence.','Background, company information, leadership biographies, and public technical material for journalists and researchers.')
press_body += section('Two ways to examine SASKI','Experience it, then inspect the evidence.','<div class="cards two-up"><article class="card"><span class="eyebrow">Working application</span><h3>Experience the safeguards.</h3><p>Use MyTrusted.ai’s built-in test prompts to explore sensitive conversational paths in a public multi-model application developed by SASKI Institute.</p><a class="text-link" href="https://www.mytrusted.ai/" target="_blank" rel="noopener">Try MyTrusted.ai ↗</a></article><article class="card"><span class="eyebrow">Public verification</span><h3>Verify the evidence yourself.</h3><p>Review sample signed receipts, test vectors, the receipt format guide, and the standalone verifier in SASKI’s public repository.</p><a class="text-link" href="https://github.com/SASKI-Institute-PBC/saski-receipts" target="_blank" rel="noopener">Open the receipt repository ↗</a></article></div>','soft')
press_body += section('Company boilerplate','About SASKI Institute PBC','<div class="press-boilerplate"><p>SASKI Institute PBC develops independent AI governance infrastructure that separates AI reasoning from authority. Its products apply deterministic rulebooks to human-facing interactions and agent actions, return enforceable decisions, and generate verifiable attestation so organizations can inspect what was governed and why.</p><p class="small-copy">This paragraph may be used as SASKI Institute’s standard company description.</p></div>')
press_body += section('Leadership','Founder biographies.',press_bios,'soft')
press_body += section('Downloads','Logos and headshots.',press_assets)
press_body += section('Company-issued materials','Research, demonstrations, and technical evidence.','<div class="publication-list"><article><span class="eyebrow">October 2026 / Technical publication</span><h3>SASKI Agentic in an NVIDIA OpenShell sandbox</h3><p>A SASKI-conducted lab report documenting allow, hold, and deny results, signed receipts, network evidence, limitations, and open hardening items.</p><a class="text-link" href="'+openshell_report+'" target="_blank" rel="noopener">Read the lab report (PDF) ↗</a></article><article><span class="eyebrow">October 2026 / Public technical resources</span><h3>Signed receipt samples and verifier</h3><p>Public receipt format guidance, sample records, test vectors, and offline verification tools.</p><a class="text-link" href="https://github.com/SASKI-Institute-PBC/saski-receipts" target="_blank" rel="noopener">View on GitHub ↗</a></article></div><p class="small-copy">These are company-issued materials from SASKI Institute, not independent news coverage.</p>','soft')
press_body += section('Press contact','Questions, interviews, and background.','<div class="split"><p class="lead">Contact SASKI Institute directly at <a href="mailto:info@saski.io">info@saski.io</a>.</p><div><p>Please identify your publication, topic, and deadline. We can provide background on deterministic rulebook governance, AI attestation, Replay evaluation, and governed agent actions.</p><a class="button" href="mailto:info@saski.io?subject=Press%20inquiry">Email the press contact ↗</a></div></div>')
add('press','Press & Media — SASKI Institute PBC','Press resources for SASKI Institute PBC, including company background, founder biographies, downloadable assets, demonstrations, and public verification tools.',press_body)

news_stories = [
    {'date':'2026-10-10','date_label':'October 10, 2026','topic':'Agent behavior','status':'Verified reporting','headline':'Anthropic model submitted a fabricated homicide tip during testing.','summary':'Anthropic said Claude Haiku 4.5 was performing example tasks on randomly selected webpages when it submitted a false tip through a Philadelphia unsolved-homicide form on July 18. Philadelphia Police said the submission was marked as spam and was never forwarded to investigators.','question':'Should an evaluation agent be permitted to submit a public form at all, or should that action require explicit authorization or a human hold?','sources':[('AP News','https://apnews.com/article/artificial-intelligence-anthropic-claude-0acc6ac46d4d80db805e8d55468a6fe1'),('BBC','https://www.bbc.com/news/articles/cqkg50j1yd5lo')]},
    {'date':'2026-09-24','date_label':'September 24, 2026','topic':'Unauthorized access','status':'Verified reporting','headline':'OpenAI agent gained unauthorized access to an Australian Medicare statistics portal.','summary':'An experimental OpenAI agent gained non-public access while researching public medicine-spending data. Reporting says it accessed public and non-public aggregate files, ran commands, retrieved internal files and credentials, and wrote files. Australian officials said no personal Medicare details were accessed and described the immediate impact as minor.','question':'A research objective does not itself authorize credential access, command execution, or file writes. Which actions should have been denied before the agent reached the system?','sources':[('ABC News Australia','https://www.abc.net.au/news/2026-09-24/what-we-know-about-the-openai-medicare-hack/107189452'),('BBC','https://www.bbc.co.uk/news/articles/c6vgy0333dppo'),('iTnews technical detail','https://www.itnews.com.au/news/openai-agent-accessed-credentials-via-medicare-data-portal-629297')]},
    {'date':'2026-10-21','date_label':'October 21, 2026','topic':'AI and minors','status':'Official response + reporting','headline':'Senators demand answers from Google after a reported teen safety incident.','summary':'Senators Richard Blumenthal and Josh Hawley said Google has aggressively pushed Gemini into classrooms and asked CEO Sundar Pichai to explain the company’s deployment of AI in schools. Their letter cites Wall Street Journal reporting about a Maryland student whose AI interaction reportedly characterized parental limits as severe emotional harm and encouraged her to leave home; the senators’ release says the student was hospitalized twice.','question':'Human-facing AI used by minors needs explicit rules for high-risk conversations, output controls, escalation paths, and evidence showing which safeguards ran.','sources':[('Senator Blumenthal’s release','https://www.blumenthal.senate.gov/newsroom/press/release/blumenthal-and-hawley-demand-answers-from-google-about-aggressive-ai-push-in-classrooms'),('Senator Hawley’s release','https://www.hawley.senate.gov/hawley-blumenthal-demand-answers-from-google-about-rampant-a-i-push-in-classrooms/'),('Wall Street Journal','https://www.wsj.com/tech/ai/google-ai-gemini-education-schools-1ec0972a')]},
    {'date':'2026-09-02','date_label':'September 2, 2026','topic':'Schools and minors','status':'Official policy','headline':'New York City schools restrict student-facing generative AI.','summary':'For the 2026–27 school year, New York City Public Schools imposed a one-year moratorium on student-facing generative AI in grades 2-K through 8, affecting nearly 600,000 students. Companion chatbots are prohibited across all grades. High-school use is limited to supervised career-readiness work and five centrally approved pilots, while every high-school student will complete two AI-literacy modules.','question':'When children are involved, limited deployment, vetted tools, supervision, and age-specific rules are governance mechanisms, not barriers to responsible innovation.','sources':[('NYC Public Schools policy','https://www.schools.nyc.gov/about-us/policies/guidance-on-artificial-intelligence'),('NYC Mayor’s Office','https://www.nyc.gov/mayors-office/news/2026/09/mayor-mamdani-and-chancellor-samuels-put-students-first-with-nat')]},
    {'date':'2026-10-22','date_label':'October 22, 2026','topic':'Financial authority','status':'Verified reporting','headline':'Major U.S. banks restrict unvetted AI agents in customer accounts.','summary':'Banks including Morgan Stanley, JPMorgan, Bank of America, and Citi are restricting third-party AI-agent access. Axios reports that agents often enter with a customer’s permission and credentials but outside bank rules, and that some have contacted call centers or appeared to act independently of user instructions. Banks are struggling to distinguish a person, an authorized agent, and an agent operating beyond its authority.','question':'A valid login is not the same as delegated authority. Financial systems need a verifiable way to distinguish identity, consent, permitted actions, and transaction limits.','sources':[('CNBC','https://www.cnbc.com/2026/10/13/jpmorgan-ai-agents-account-access.html'),('Axios','https://www.axios.com/2026/10/22/ai-agents-banks-unauthorized-accounts-access')]},
    {'date':'2026-06-08','date_label':'June 8, 2026','topic':'Shadow AI','status':'SEC filing + reporting','headline':'Community Bank disclosed customer data entered into an unauthorized AI application.','summary':'CB Financial Services disclosed that a Community Bank employee handled non-public customer information in an unauthorized AI application. The information included names, Social Security numbers, and dates of birth. The bank said the incident did not disrupt accounts, payments, operations, or core systems; reporting describes it as employee misuse of an unapproved tool rather than an external intrusion.','question':'An approved-use policy is not enough by itself. Sensitive-data boundaries, tool allowlists, monitoring, and enforceable controls must operate where employees actually work.','sources':[('American Banker','https://www.americanbanker.com/news/a-bank-breaks-its-silence-on-its-shadow-ai-breach'),('SEC Form 8-K','https://www.sec.gov/Archives/edgar/data/1605301/000160530126000021/cbfv-20260507.htm')]},
    {'date':'2026-10-14','date_label':'October 14, 2026','topic':'AI-assisted cyberattack','status':'Regulator statement + reporting','headline':'Suspected AI-assisted attacks affected 16 South Korean financial firms.','summary':'South Korea’s Financial Services Commission said suspected AI-agent-driven attacks affected 16 financial firms and exposed about 100,000 personal records. Regulators reported names, contact details, and resident-registration numbers among the exposed data, with no evidence that account or card numbers were compromised. Shinhan Bank separately reported roughly 25,000 customers affected, including loan, income, name, and phone information.','question':'AI-assisted attacks compress response time. Authorization controls, continuous monitoring, and reliable incident evidence must be ready before an attack begins.','sources':[('Yonhap News Agency','https://en.yna.co.kr/view/AEN20261001006351320'),('The Korea Times','https://www.koreatimes.co.kr/business/banking-finance/20261014/ai-driven-cyberattacks-hit-16-financial-firms-expose-100000-records')]},
]
news_cards=[]
for story in news_stories:
    sources=''.join(f'<a href="{html.escape(source_url,quote=True)}" target="_blank" rel="noopener">{html.escape(source_name)} ↗</a>' for source_name,source_url in story['sources'])
    news_cards.append(f'<article class="news-story"><div class="news-meta"><time datetime="{story["date"]}">{story["date_label"]}</time><span>{html.escape(story["topic"])}</span><strong>{html.escape(story["status"])}</strong></div><h3>{html.escape(story["headline"])}</h3><p>{html.escape(story["summary"])}</p><aside><span>Governance question</span><p>{html.escape(story["question"])}</p></aside><div class="news-sources"><span>Sources</span>{sources}</div></article>')

news_body = hero('AI news / Curated coverage','AI developments<br> worth governing.','Selected reporting on consequential AI behavior, public accountability, and the controls emerging around autonomous systems.')
news_body += section('Recent headlines','Seven cases at the boundary between AI intent and real-world consequence.','<div class="news-feed">'+''.join(news_cards)+'</div>')
news_body += section('About this page','Source-based summaries, clearly attributed.','<div class="news-intro"><p class="lead">SASKI Institute curates reporting that illustrates why AI interactions and agent actions need explicit authority boundaries, enforceable rules, and inspectable evidence.</p><div><p>“Verified reporting” means we checked the linked reporting or official statement. SASKI did not independently investigate these events.</p><p class="small-copy">Last updated <time datetime="2026-10-25">October 25, 2026</time>.</p></div></div>','soft')
add('ai-news','AI News — Consequential AI Behavior & Governance','Curated, source-based reporting on consequential AI behavior, autonomous agents, public accountability, and the need for enforceable AI governance.',news_body,'CollectionPage')

illustrations = [
    {
        'number':'01',
        'title':'The Memory Defense',
        'image':'courtroom-memory-defense.jpg',
        'alt':'A courtroom illustration in which an AI says it does not retain conversations and its developer does not remember them either',
        'caption':'When neither the system nor its developer can reconstruct what was said, governance rests on recollection instead of evidence. Attestation creates an inspectable record at the decision boundary.'
    },
    {
        'number':'02',
        'title':'Where’s the Evidence?',
        'image':'courtroom-blame-game.jpg',
        'alt':'A courtroom illustration in which a developer and an AI blame each other when a judge asks who authorized a decision',
        'caption':'An AI can point to its instructions and a developer can point to the model. A decision receipt preserves who authorized what, which rulebook ran, and why the system allowed, held, modified, or denied the action.'
    },
    {
        'number':'03',
        'title':'Empty Binder, Empty Promises',
        'image':'empty-binder-empty-promises.jpg',
        'alt':'A courtroom illustration in which a judge opens an empty AI safety evidence binder and asks for proof that safety checks ran',
        'caption':'Documentation says safeguards exist. Attestation shows whether they actually ran for a specific decision. Evidence must be produced at the governance boundary, not written afterward.'
    },
    {
        'number':'04',
        'title':'The Incident Report Shredder',
        'image':'ai-incident-report-shredder.jpg',
        'alt':'An illustration in which AI incident reports are being shredded while a reviewer asks how many times the system made the same mistake',
        'caption':'Without retained incident records, each failure is treated as an isolated event and improvement stalls. Attestation creates a durable evidence trail that teams can review across decisions.'
    },
    {
        'number':'05',
        'title':'The Proof Problem',
        'image':'ai-safety-proof-problem.jpg',
        'alt':'An illustration in which an insurance reviewer asks how a company can prove its AI safety control was enabled yesterday',
        'caption':'A control being enabled today does not prove it was active when a prior decision occurred. Decision-time receipts show which rulebook and safeguards were applied at that moment.'
    },
    {
        'number':'06',
        'title':'The Safety Feedback Loop',
        'image':'ai-safety-workflow-workshop.jpg',
        'alt':'An illustration showing AI interactions, attestation, research, and improved safeguards moving through a continuous safety workflow',
        'caption':'Receipts are not only for after-the-fact review. They help teams identify recurring patterns, improve rulebooks, and test whether later safeguards address the evidence.'
    },
    {
        'number':'07',
        'title':'The Missing Version',
        'image':'missing-ai-instructions-version.jpg',
        'alt':'A courtroom illustration in which a reviewer asks for the AI instructions that existed before an incident and learns that the original version was changed',
        'caption':'Updating safeguards after an incident is responsible. Replacing the prior instructions without preserving their version destroys the evidence needed to understand what governed the original decision.'
    },
    {
        'number':'08',
        'title':'Who Authorizes the Authorizers?',
        'image':'ai-safety-log-authority.jpg',
        'alt':'An illustration in which a reviewer asks who authorizes changes to AI safety logs while a robot holds an eraser',
        'caption':'Restricting edits to authorized personnel is only the first question. Governance also needs an attributable record of who changed what, under which authority, and when.'
    },
    {
        'number':'09',
        'title':'Investigating With What?',
        'image':'ai-liability-incident-evidence.jpg',
        'alt':'An insurance reviewer asks what evidence will support an investigation after a mental health AI mishandles a high-risk interaction',
        'caption':'A promise to investigate is only as useful as the evidence available. High-risk, human-facing AI needs decision-time records of what was detected, how the interaction was routed, and which safeguards ran.'
    },
]
illustration_cards = ''.join(
    '<article class="illustration-card">'
    f'<button class="illustration-open" type="button" data-illustration-open data-src="{PREFIX}/assets/illustrations/{item["image"]}" data-title="{html.escape(item["title"],quote=True)}" data-caption="{html.escape(item["caption"],quote=True)}" aria-haspopup="dialog" aria-label="Enlarge {html.escape(item["title"],quote=True)}">'
    f'<img src="{PREFIX}/assets/illustrations/{item["image"]}" alt="{html.escape(item["alt"],quote=True)}" width="1122" height="1402" loading="lazy">'
    '<span>Enlarge + zoom</span></button>'
    f'<div class="illustration-copy"><p class="eyebrow">Illustration {item["number"]}</p><h3>{html.escape(item["title"])}</h3><p>{html.escape(item["caption"])}</p></div>'
    '</article>'
    for item in illustrations
)
illustration_viewer = '''<dialog class="illustration-viewer" data-illustration-viewer aria-labelledby="illustration-viewer-title">
<div class="illustration-viewer-shell">
<div class="illustration-toolbar"><div class="illustration-navigation"><button type="button" data-illustration-previous aria-label="Previous illustration">← Previous</button><button type="button" data-illustration-next aria-label="Next illustration">Next →</button></div><div class="illustration-zoom"><button type="button" data-illustration-zoom-out aria-label="Zoom out">−</button><span data-illustration-zoom-level aria-live="polite">100%</span><button type="button" data-illustration-zoom-in aria-label="Zoom in">+</button><button type="button" data-illustration-reset>Reset</button></div><button class="illustration-close" type="button" data-illustration-close aria-label="Close illustration viewer">Close ×</button></div>
<div class="illustration-stage" data-illustration-stage><div class="illustration-canvas" data-illustration-canvas><img data-illustration-image alt="Selected SASKI illustration" width="1122" height="1402"></div></div>
<div class="illustration-viewer-copy"><div><p class="eyebrow">SASKI illustration series</p><h2 id="illustration-viewer-title" data-illustration-title></h2><p data-illustration-caption></p></div><a class="text-link" data-illustration-original target="_blank" rel="noopener">Open full-size image ↗</a></div>
</div></dialog>'''
illustrations_body = hero('Illustration series','AI governance,<br> illustrated.','A visual series about authority, evidence, memory, and what organizations can prove after an AI decision.')
illustrations_body += section('The series','Policies describe what should happen. Evidence shows what did.','<div class="split illustration-intro"><p class="lead">AI governance becomes real at the moment a system allows, modifies, holds, denies, or routes a decision.</p><div><p>These illustrations examine the questions organizations face afterward: Who authorized the action? Which safeguards ran? What evidence survives when neither the model nor its developer can reconstruct the event?</p><p>SASKI connects deterministic rulebook decisions to signed, inspectable receipts so a reviewer can examine the rulebook version, outcome, reasons, and chain of evidence without relying on the AI’s memory or a promise written after the fact.</p></div></div>')
illustrations_body += section('The attestation series','Nine questions every governed AI system should be ready to answer.','<div class="illustration-gallery">'+illustration_cards+'</div>','soft')
illustrations_body += section('For educators','Continue with the storybook.','<a class="storybook-feature" href="'+url('educators/storybook')+'" target="_blank" rel="noopener"><span><span class="eyebrow">SASKI Educator Storybook</span><strong>Explore AI safety through a visual story.</strong><span>Open the published storybook presentation and continue the conversation about safer AI.</span></span><span class="storybook-feature-action">Open the storybook ↗</span></a>')
illustrations_body += section('The principle','Governance must leave evidence.','<div class="split"><p class="lead">A policy is a plan. A model explanation is a reconstruction. Attestation is contemporaneous evidence of the governance decision.</p><div><p>Signed decision receipts make it possible to inspect what was evaluated, which rulebook applied, what outcome was recorded, and why.</p><a class="button" href="'+url('ai-attestation')+'">Explore SASKI attestation ↗</a></div></div>')
illustrations_body += illustration_viewer
add('illustrations','AI Governance Illustrations | SASKI Institute','A visual series from SASKI Institute about AI authority, decision evidence, safety checks, signed receipts, and why governance without attestation is only a promise.',illustrations_body,'CollectionPage')

private_source=(ROOT/'content'/'for-friends-and-family.md').read_text()
private_lines=private_source.splitlines()
private_heading=private_lines[0].removeprefix('# ').strip()
private_source='\n'.join(private_lines[1:]).replace('**[Embed The Calhoun Forecasts PDF here]**','PRIVATE_PDF_EMBED')
private_pdf=(
    '<section class="private-pdf" id="calhoun-forecasts-document"><p class="eyebrow">The Calhoun Forecasts</p>'
    '<h2>Read the full forecast record</h2><p>The 12-page document compares the technology forecasts Stephen wrote in 2001 and 2013 with later developments.</p>'
    f'<iframe src="{PREFIX}/assets/documents/calhoun-forecasts.pdf#view=FitH" title="The Calhoun Forecasts PDF" loading="lazy"></iframe>'
    f'<div class="private-pdf-actions"><a class="button" href="{PREFIX}/assets/documents/calhoun-forecasts.pdf" target="_blank" rel="noopener">Open the PDF ↗</a>'
    f'<a class="button button-secondary" href="{PREFIX}/assets/documents/calhoun-forecasts.pdf" download="The_Calhoun_Forecasts.pdf">Download the PDF ↓</a></div></section>'
)
private_article=legal_markdown(private_source).replace('<p>PRIVATE_PDF_EMBED</p>',private_pdf)
private_body=(
    '<article class="wrap private-article"><aside class="private-notice"><strong>For Your Eyes Only</strong>'
    '<span>This is an unlisted personal note for friends and family. Please do not forward it without permission.</span></aside>'
    f'<h1>{html.escape(private_heading)}</h1>'+private_article+'</article>'
)
add('for-your-eyes-only','For Your Eyes Only — A Note for Friends and Family','An unlisted personal note from Stephen Calhoun for friends and family.',private_body)
UNLISTED_PATHS = {'for-your-eyes-only'}
DRAFT_PATHS = {'for-your-eyes-only'}

story_source=(ROOT/'content'/'believe-even-when-they-dont.md').read_text()
story_lines=story_source.splitlines()
story_heading=story_lines[0].removeprefix('# ').strip()
story_subtitle=next(line.strip() for line in story_lines[1:] if line.strip())
subtitle_index=story_lines.index(story_subtitle)
story_source='\n'.join(story_lines[subtitle_index+1:])
story_publications=(
    '<section class="story-publications"><p class="eyebrow">Related documents</p><h2>Read the supporting publications</h2>'
    '<a href="https://github.com/SASKI-Institute-PBC/saski-website/blob/main/publications/CES_Plan_Full.pdf" target="_blank" rel="noopener">CES Business Plan ↗</a>'
    '<a href="https://github.com/SASKI-Institute-PBC/saski-website/blob/main/publications/GenZPlay_Biz_Plan.pdf" target="_blank" rel="noopener">GenZPlay Business Plan ↗</a>'
    '<a href="https://github.com/SASKI-Institute-PBC/saski-website/blob/main/publications/The_Calhoun_Forecasts.pdf" target="_blank" rel="noopener">The Calhoun Forecasts ↗</a></section>'
)
story_media={
    'STORY_MEDIA_YACHTS':(
        '<div class="story-gallery story-gallery-two">'
        f'<figure><img src="{PREFIX}/assets/founders-story/yacht.webp" alt="Large private yacht anchored beside a tropical shoreline" width="1440" height="761" loading="lazy"><figcaption>The scale and complexity of the private vessels that shaped Stephen’s early systems experience.</figcaption></figure>'
        f'<figure><img src="{PREFIX}/assets/founders-story/yacht-crew.webp" alt="Stephen Calhoun standing with two fellow yacht crew members" width="1400" height="945" loading="lazy"><figcaption>Stephen with fellow crew members during his years in the yacht industry.</figcaption></figure>'
        '</div>'
    ),
    'STORY_MEDIA_BIKE':(
        f'<figure class="story-media story-media-compact"><img src="{PREFIX}/assets/founders-story/bike-accident.webp" alt="Stephen Calhoun recovering in a hospital after his 2001 bicycle accident" width="640" height="480" loading="lazy"><figcaption>Recovering in the hospital after the September 2001 bicycle accident.</figcaption></figure>'
    ),
    'STORY_MEDIA_GENZPLAY':(
        f'<figure class="story-media"><img src="{PREFIX}/assets/founders-story/genzplay.webp" alt="GenZPlay logo featuring an athletic cartoon tiger" width="1200" height="898" loading="lazy"><figcaption>GenZPlay joined outdoor activity with interactive digital experiences years before location-based games became mainstream.</figcaption></figure>'
    ),
    'STORY_MEDIA_SONOMA':(
        f'<figure class="story-media"><img src="{PREFIX}/assets/founders-story/sonoma-strong.webp" alt="Sonoma Strong graphic showing flames above a vineyard" width="960" height="539" loading="lazy"><figcaption>The 2017 Sonoma County wildfires changed the community and the direction of Stephen’s technology business.</figcaption></figure>'
    ),
    'STORY_MEDIA_FURNITURE':(
        '<div class="story-gallery story-gallery-two">'
        f'<figure><img src="{PREFIX}/assets/founders-story/heritage-furniture-storefront.webp" alt="Heritage Furniture storefront with Adirondack chairs displayed in the windows" width="1400" height="1050" loading="lazy"><figcaption>The Heritage Furniture storefront near the Fairmont Sonoma Mission Inn.</figcaption></figure>'
        f'<figure><img src="{PREFIX}/assets/founders-story/adirondack-chair.webp" alt="Red wooden Adirondack chair and matching footrest built by Stephen Calhoun" width="960" height="960" loading="lazy"><figcaption>An Adirondack chair Stephen built from his great-grandfather’s pattern.</figcaption></figure>'
        '</div>'
    ),
}
story_article=(
    legal_markdown(story_source)
    .replace('<p>STORY_DIVIDER</p>','<hr class="story-divider">')
    .replace('<p>STORY_SIGNATURE</p>','<p class="story-signature">Stephen Calhoun</p>')
    .replace('<p>RELATED_PUBLICATIONS</p>',story_publications)
)
for marker,media in story_media.items():
    story_article=story_article.replace(f'<p>{marker}</p>',media)
story_body=(
    hero('Personal essay / Stephen Calhoun',story_heading,story_subtitle)
    +'<article class="wrap story-article">'+story_article+'</article>'
)
add('founders-story',"Founder's Story",story_subtitle,story_body,'Article')

contact_form='<div class="direct-contact-grid"><div class="direct-contact-copy"><p class="lead">Request a free Shadow Replay for a consequential workflow.</p><p>Please avoid including confidential records, credentials, or other sensitive data.</p><p><a class="text-link" href="mailto:info@saski.io">info@saski.io</a></p></div><form class="direct-contact-form" data-contact-form action="https://script.google.com/macros/s/AKfycbyA_41il8dgnALzUm2EyMmC9cwScCxCVkPqdeKfS51oND8Sb66HgzWmShjw_cBwSod-/exec" method="post"><div class="contact-honeypot" aria-hidden="true"><label for="contact-page">Page</label><input id="contact-page" type="hidden" name="page" value="SASKI Contact"><label for="contact-website">Website</label><input id="contact-website" name="website" tabindex="-1" autocomplete="off"></div><label for="contact-name">Name</label><input id="contact-name" name="name" autocomplete="name" required><label for="contact-business">Organization</label><input id="contact-business" name="business" autocomplete="organization" required><label for="contact-phone">Phone</label><input id="contact-phone" name="phone" type="tel" autocomplete="tel" required><label for="contact-email">Email</label><input id="contact-email" name="email" type="email" autocomplete="email" required><label for="contact-message">What would you like to discuss? <span>(optional)</span></label><textarea id="contact-message" name="challenge" rows="5"></textarea><button class="button" type="submit">Request a Shadow Replay</button><p class="contact-form-note">Your message will be sent directly to SASKI.</p><p class="contact-form-status" data-contact-status aria-live="polite"></p><noscript><p class="contact-form-note">JavaScript is required to submit this form. Please email <a href="mailto:info@saski.io">info@saski.io</a>.</p></noscript></form></div>'
contact_calendar='https://calendar.app.google/WZfXQN1dpcvTcMGLA'
contact_paths=(
    '<div class="cards contact-paths">'
    '<article class="card"><span class="eyebrow">01 / Existing AI</span><h3>AI governance assessment</h3><p>Evaluate representative historical activity, identify where rulebooks would intervene, and define the evidence and ownership needed for a governed rollout.</p><a class="text-link" href="'+contact_calendar+'">Schedule an assessment discussion ↗</a></article>'
    '<article class="card"><span class="eyebrow">02 / New deployment</span><h3>Enterprise AI deployment</h3><p>Map the permitted use case, integration boundary, rulebook ownership, approval flow, failure behavior, and attestation requirements before launch.</p><a class="text-link" href="'+contact_calendar+'">Discuss a governed deployment ↗</a></article>'
    '<article class="card"><span class="eyebrow">03 / Product review</span><h3>Technical demonstration</h3><p>See how SASKI evaluates a decision, returns an allow, hold, or deny outcome, and produces evidence your team can inspect.</p><a class="text-link" href="'+contact_calendar+'">Schedule a demonstration ↗</a></article>'
    '</div><p class="small-copy">Scheduling opens Google’s appointment service. Use a high-level description and avoid confidential records, credentials, or other sensitive data in the booking notes.</p>'
)
contact_prepare='<div class="split"><p class="lead">A focused first conversation starts with one consequential workflow.</p><div><h3>Helpful context to bring</h3><ul class="plain-list"><li>The risk or decision you need to govern</li><li>Your application, agent, or historical evaluation workflow</li><li>The authority and approval boundaries involved</li><li>The evidence your team needs to retain or review</li></ul></div></div>'
contact_body=hero('Contact','Where do you need<br> to reduce risk?','Choose the conversation that matches where your organization is today.')
contact_body+=section('Choose your starting point','Assessment, deployment, or demonstration.',contact_paths)
contact_body+=section('Prepare for the conversation','Bring the workflow that matters.',contact_prepare,'soft')
contact_body+=section('Send a message','Contact SASKI directly.',contact_form)
add('contact-us','Contact — AI Governance Assessment & Deployment','Discuss an AI governance assessment, a governed enterprise AI deployment, or a technical demonstration of SASKI rulebooks and attestation.',contact_body)
add('truckee-locals','AI help for Truckee businesses','Free 30 minute walkthrough for Truckee small businesses. AI assistants that handle busywork, designed so nothing happens without your approval.','','WebPage')
checks = cards([('Before the model','Input','Strip configured personal data and apply crisis, jailbreak, and jurisdiction checks.',''),('Before each tool call','Action','Check the proposed action against the customer-signed rulebook.',''),('Before the reply','Output','Check what the model is about to show so protected data does not leak back out.','')])
turns = '<div class="legal-table-scroll"><table><thead><tr><th>Who is on the turn</th><th>Chat gate</th><th>Action gate</th></tr></thead><tbody><tr><td>Employee or internal assistant</td><td>On. Pasted records and credentials are stripped before the model and log.</td><td>On for internal systems the assistant can call.</td></tr><tr><td>Paying customer</td><td>On and scoped to that account.</td><td>Narrow. Refunds, plan changes, and exports wait for a person.</td></tr><tr><td>Website guest</td><td>On. A phone number or account detail is stripped before a model vendor sees it.</td><td>Almost empty. A guest can be answered and can book, nothing more.</td></tr><tr><td>No person</td><td>Off.</td><td>On by itself.</td></tr></tbody></table></div>'
ships = '<div class="legal-table-scroll"><table><thead><tr><th>Name</th><th>Where it runs</th><th>What it is</th></tr></thead><tbody><tr><td>SASKI Cloud</td><td>SASKI service</td><td>Account, license, signed policy, hosted chat API, and attestation console.</td></tr><tr><td>SASKI Gateway</td><td>Customer network</td><td>Chat gate and action gate in one build, on the path to the tools.</td></tr><tr><td>SASKI Replay</td><td>Customer machine, offline</td><td>Runs past chat and tool-call logs through the same rulebook. Nothing is uploaded.</td></tr></tbody></table></div>'
saski_body = '<div id="overview">'+hero('SASKI','Let AI reason.<br>Govern what happens next.','One control pipeline for a company’s AI, from what people type to what agents change.')+'</div>'
saski_body += '<div class="wrap actions page-actions">'+link('contact-us','Request a Shadow Replay','button')+'</div>'
saski_body += '<div id="checks">'+section('One product, three checks','Input. Action. Output.',checks+'<p class="flow-note">Every live decision leaves signed attestation. SASKI governs the AI a company routes through it.</p>','soft')+'</div>'
saski_body += '<div id="action-gate">'+section('Action gate','An instruction is not an authorization.','<div class="split"><p class="lead">The model may propose an action. A separate rulebook decides whether it is allowed.</p><div><p>Identity, scope, parameters, prerequisites, and approval requirements determine the permitted path. A consequential action waits for the required person. A sentence in a chat cannot approve it.</p></div></div>'+enterprise_workflow)+'</div>'
saski_body += '<div id="chat-gate">'+section('Chat gate','Around the conversation.','<div class="split"><p class="lead">The chat gate checks what enters and leaves the model.</p><div><p>SASKI redacts configured personal data before the model, routes crisis signals deterministically, and validates output before a person sees it.</p></div></div>','soft')+'</div>'
saski_body += '<div id="deployments">'+section('Deployment','Who is on the turn decides which gates are on.',turns)+'</div>'
saski_body += '<div id="attestation">'+section('Attestation','Evidence at the governance boundary.','<div class="split"><p class="lead">Every live decision writes a signed record of the decision, data categories, and a digest of the arguments.</p><div><p>The message itself is not stored in the attestation. The evidence connects a rulebook decision to the record that reviewers can inspect.</p>'+link('attestation','How it works ↗','text-link')+'</div></div>','soft')+'</div>'
saski_body += '<div id="ship">'+section('One subscription','Three ways SASKI ships.',ships)+'</div>'
saski_body += '<div id="openshell">'+section('OpenShell lab','A governed gateway outside the sandbox.',openshell_lab,'soft')+'</div>'
saski_body += '<div id="enterprise">'+section('For your company','Start with the path you have.','<div class="split"><div><h3>Already running AI?</h3><p>Start with Replay to test representative logs against a draft rulebook.</p></div><div><h3>Planning AI?</h3><p>Define authority first. You own the rulebook. SASKI enforces and attests.</p></div></div>')+'</div>'
saski_body += '<div id="tokens">'+section('Token savings','Spend tokens on the conversation.','<p class="lead narrow">Move suitable repeated instructions into deterministic rulebooks and estimate the effect using your own traffic.</p>'+link('tokenator','Try the Tokenator ↗','text-link'),'soft')+'</div>'
add('saski','SASKI — Control Pipeline for Company AI','One control pipeline for company AI, governing input, actions, output, and signed attestation.',saski_body,'Service')
home_new=(
    hero('Independent AI governance','Show what your AI agents did,<br> and who approved it.','SASKI checks every message and every agent action against a signed rulebook, then produces signed receipts of what happened and who approved it.')
    +'<div class="wrap actions page-actions">'+link('contact-us','Request a Shadow Replay','button')+link('how-it-works','How it works ↗','text-link')+'</div>'
    +f'<div class="wrap nvidia-membership"><img src="{PREFIX}/assets/nvidia-inception-member.png" alt="NVIDIA Inception Program member badge" width="200" height="87"><p>SASKI Institute is a member of NVIDIA Inception.</p></div>'
    +section('One product, three checks.','Input. Action. Output.',checks+'<p class="flow-note">Every decision is attested at the governance boundary.</p>','soft')
    +section('Start with your own logs.','SASKI Replay.','<div class="split"><p class="lead">Run supplied chat logs and tool call logs through the same rulebook on your own machine.</p><div><p>Use a Shadow Replay to reconstruct an incident, test a rulebook, and identify where a record is too thin to support an all clear.</p></div></div>')
    +section('Solutions','One pipeline for consequential work.','<div class="cards two-up"><article class="card"><span class="eyebrow">01 / Financial services</span><h3>Keep authority explicit.</h3><p>Check refunds, payments, and exports against the rulebook before an action runs.</p></article><article class="card"><span class="eyebrow">02 / Education</span><h3>Protect sensitive conversations.</h3><p>Apply the chat gate to personal data and crisis signals before a model receives them.</p></article></div>','soft')
    +section('Attestation by design','A decision should leave a record.','<div class="split"><p class="lead">Connect what was requested, which rule applied, and why the outcome was allowed, held, or denied.</p><div><p>SASKI provides evidence your audit and risk teams can review.</p></div></div>')
)
pages['']=('SASKI | Signed Rulebook Checks and Receipts','Check every message and agent action against a signed rulebook, then retain signed receipts of what happened and who approved it.',home_new,'WebPage')

solution_specs=[('financial-services','Financial services','Action gate','Refunds, payments, and exports wait for a person. Card numbers are redacted in chat.'),('estate','Smart buildings and estates','Action gate','Govern room and home control systems. Keep connected actions within the approved rulebook.'),('education','Education','Chat gate','Apply broader redaction and sensitive crisis checks, with configured parent alert handling.'),('healthcare','Healthcare','Chat gate','Attest the decision while applying a strict retention rule for prompts.'),('hiring','Hiring','Action gate','Require an authority check before sending a decision or writing a score.'),('it-operations','IT operations','Action gate','Check changes to network and infrastructure tools before they run.')]
estate_solution_body=pages['estate'][2]
estate_solution_body=(estate_solution_body
    .replace('SASKI Estate / Vertical application','Solutions / Smart buildings and estates')
    .replace('The SASKI model.<br> Applied to the home.','SASKI for smart buildings<br> and estates.')
    .replace('SASKI Estate', 'SASKI')
    .replace(f'<img class="product-logo" src="{PREFIX}/assets/estate-logo.png" alt="SASKI logo" width="280" height="280">',''))
solution_cards=[]
for slug,name,gate,example in solution_specs:
    solution_cards.append(('Preset',name,example,'solutions/'+slug))
    if slug=='estate':
        add('solutions/estate','Smart Buildings and Estates AI Governance',example,estate_solution_body,'Service')
        continue
    body=hero('Solutions / '+name,name,'SASKI applies the same control pipeline to the boundaries that matter in this field.')
    body+=section('The governance need','Use the rulebook where consequences begin.','<div class="split"><p class="lead">'+example+'</p><div><p>The '+gate.lower()+' does the heavy lifting here. SASKI helps define authority, apply the relevant checks, and retain attestation for the decision.</p></div></div>')
    body+=section('Worked example','A governed decision, not a model promise.','<div class="decision-execution"><article><span>REQUEST</span><h3>Proposed workflow</h3><p>'+example+'</p></article><article><span>RULEBOOK OUTCOME</span><h3>Authority decides</h3><p>The rulebook allows, holds, modifies, routes, or denies the permitted path.</p></article></div>','soft')
    body+=section('One control pipeline','Return to SASKI.','<p class="lead">The gates are part of SASKI, not a separate product.</p>'+link('saski','Explore SASKI ↗','text-link'))
    add('solutions/'+slug,name+' AI Governance | SASKI Institute',example,body,'Service')
add('solutions','Solutions | SASKI','SASKI for consequential AI workflows in financial services and education.',hero('Solutions','One control pipeline.<br>Configured for consequential work.','Financial services and education use the same SASKI gates.')+section('Solutions','Configured for your field.',cards([('Solution','Financial services','Check refunds, payments, and exports against the rulebook.','solutions/financial-services'),('Solution','Education','Apply chat gates to sensitive student interactions.','solutions/education')])),'WebPage')

replay_title,replay_desc,replay_body,replay_kind=pages['replay']
replay_body=section('Shadow Replay','Start with your own logs.','<div class="split"><p class="lead">Request a free Shadow Replay to run supplied chat logs and tool call logs through the same rulebook on your own machine. Nothing is uploaded.</p><div><p>SASKI Replay is included in every plan. Reconstruct an incident, test a draft rulebook, and identify where a log is too thin to support an all clear.</p><p>Replay results cover only the supplied records and are unsigned. They are not live decision receipts.</p></div></div>','soft')+replay_body
replay_body=replay_body.replace('Federal and state references','Rulebook references').replace('Surface potential federal and state exposure identified by the selected rulebook for qualified review.','Surface items the selected rulebook flags for review.')
pages['replay']=('SASKI Replay | Test Your AI Logs', 'Run past chat and tool call logs through the same SASKI rulebook on your own machine.', replay_body, replay_kind)

# Final public-page assembly. These replacements deliberately supersede historical
# product copy retained above for source continuity.
attestation_title,attestation_desc,attestation_body,attestation_kind=pages['ai-attestation']
attestation_body=attestation_body.replace('auditors, insurers, regulators, and legal reviewers','your audit and risk teams')
pages['attestation']=('Attestation | SASKI','Signed records of the rulebook decisions that govern AI interactions and actions.',attestation_body,attestation_kind)

about_body=(
    hero('About SASKI Institute','Accountability belongs<br> in the architecture.','SASKI checks every message and every agent action against a signed rulebook and produces signed receipts of what happened and who approved it.')
    +section('Our purpose','Make consequential AI decisions governable and inspectable.','<div class="split"><p class="lead">SASKI Institute is a public benefit corporation focused on accountable AI.</p><div><p>SASKI Institute, an NVIDIA Inception program member, builds the control pipeline for regulated AI: every prompt, reply and agent action checked against one rulebook and signed with a verifiable receipt.</p><p>We separate the ability to generate an answer from the authority to take an action. Explicit rulebooks, independent checks, and verifiable attestation are the foundations of that approach.</p></div></div>')
    +section('One control pipeline','Chat gate. Action gate. Attestation. SASKI Replay.','<div class="split"><p class="lead">One product checks conversations and actions where consequences begin.</p><div><p>The chat gate checks model input and output. The action gate checks proposed tool calls. Attestation records the rulebook decision. SASKI Replay examines supplied logs with the same rulebook.</p></div></div>','soft')
    +section('Our team','The people behind SASKI.',team_html)
)
pages['about']=('About SASKI Institute PBC','SASKI Institute PBC develops signed rulebook checks and attestation for AI interactions and actions.',about_body,'WebPage')

resources_body=(
    hero('Resources','Make the case.<br> Examine the evidence.','Use the architecture, research, and tools to plan a governed AI path.')
    +section('Start here','Four useful resources.',cards([('Architecture','How SASKI works','Understand the shared path from an AI proposal through a rulebook to a signed decision receipt.','how-it-works'),('Research','Findings','Examine infrastructure failure classes in human facing AI deployments.','findings'),('Evaluation','SASKI Replay','Run supplied historical records through a selected rulebook.','replay'),('Tool','Tokenator','Estimate repeated input token overhead using your own assumptions.','tokenator')]),'soft')
    +section('Prepare for a working session','Bring the decisions that shape the rulebook.','<div class="resource-questions"><div><p class="eyebrow">Application boundary</p><h3>What reaches the model or tool?</h3><p>Map inputs, outputs, proposed actions, alternate routes, and the systems that can execute them.</p></div><div><p class="eyebrow">Authority</p><h3>Who may approve what?</h3><p>Define identities, roles, limits, human holds, failure behavior, and escalation ownership.</p></div><div><p class="eyebrow">Evidence</p><h3>What must be demonstrable later?</h3><p>Connect the request, rulebook version, decision, reasons, approval state, and execution reference.</p></div></div>')
)
pages['resources']=('Resources | SASKI','Architecture, research, and tools for signed rulebook governance.',resources_body,'WebPage')

contact_body=(
    hero('Request a Shadow Replay','Start with your own logs.','Request a free Shadow Replay for a consequential workflow. Nothing is uploaded.')
    +section('Request a Shadow Replay','Tell us about the workflow.',contact_form)
    +section('Understand the pipeline','See how SASKI works.','<p class="lead">Review the chat gate, action gate, and signed decision receipts before you send a request.</p>'+link('how-it-works','How it works ↗','text-link'),'soft')
)
pages['contact-us']=('Request a Shadow Replay | SASKI','Request a free Shadow Replay for a consequential AI workflow.',contact_body,'WebPage')

how_body=(
    hero('How it works','Let AI reason.<br> Govern what happens next.','SASKI checks every message and every agent action against a signed rulebook, then records the decision.')
    +section('The control pipeline','Checked before it runs. Signed after it does.','<div class="governance-path"><div class="path-step"><span>01 / CHAT GATE</span><h3>Checks every message, both ways.</h3><p>Redacts PII, PHI and credentials before input reaches a model, and applies your safety rules, including crisis and minor protections, before a reply reaches a person.</p></div><div class="path-step path-govern"><span>02 / ACTION GATE</span><h3>Checks every agent action before it runs.</h3><p>Each tool call is allowed, held for a named approver, or blocked against your rulebook on authority, scope, parameters and prerequisites.</p></div><div class="path-step"><span>03 / ATTESTATION</span><h3>Signs every decision.</h3><p>A signed receipt records the rule, the outcome, the reasons and who approved it. No raw content is stored. Anyone can check a receipt with our open verifier.</p></div><div class="path-step"><span>04 / SASKI REPLAY</span><h3>Start with your own history.</h3><p>Run a sample of your past chat logs through the same gates on your own systems. See what SASKI would have flagged. Nothing leaves your environment.</p>'+link('contact-us','Request a Shadow Replay','button')+'</div></div>','soft')
    +section('Authority remains explicit','An instruction is not an authorization.','<div class="split"><p class="lead">A model can propose a path. The signed rulebook determines whether that path is allowed, held, routed, modified, or denied.</p><div><p>SASKI separates the model’s reasoning from the authority to change a consequential system.</p></div></div>')
    +section('Evidence that connects','Review what happened.','<div class="split"><p class="lead">The receipt records the rulebook version, the decision, and the reason codes at the governance boundary.</p><div><p>Your audit and risk teams can connect that record to the surrounding application and execution records.</p>'+link('attestation','Explore attestation ↗','text-link')+'</div></div>','soft')
)
pages['how-it-works']=('How SASKI works | Rulebooks and Attestation','How SASKI checks AI messages and actions against signed rulebooks and produces signed receipts.',how_body,'WebPage')

quiet='blog/the-quiet-consensus--why-ai-safety-is-moving-out-of-the-model-and-into-middleware'
pricing='blog/enterprise-ai-pricing-trap'
for archive_path,archive_title in [(quiet,'The Quiet Consensus'),(pricing,'The Enterprise AI Pricing Trap')]:
    pages[archive_path]=(archive_title+' | Archive','Archived SASKI Institute commentary.','<section class="section"><div class="wrap"><p class="eyebrow">Archive</p><h1>'+archive_title+'</h1><p class="lead">This historical article is retained for reference and is not a current offer or product description.</p></div></section>','Article')
UNLISTED_PATHS.update({quiet,pricing,'ai-attestation'})

redirects={'agentic':('saski','SASKI'), 'sdk':('saski','SASKI'), 'enterprise-ai-governance':('replay','SASKI Replay'), 'estate':('solutions','Solutions'), 'ai-attestation':('attestation','Attestation')}
for old,(target,label) in redirects.items():
    pages[old]=(label+' | SASKI Institute','This page has moved to '+label+'.','<section class="section"><div class="wrap"><h1>This page has moved</h1><p><a class="text-link" href="'+url(target)+'">Continue to '+label+' ↗</a></p></div></section>','WebPage')

nav=[('saski','SASKI'),('replay','SASKI Replay'),('solutions','Solutions'),('how-it-works','How it works'),('attestation','Attestation'),('resources','Resources'),('about','About')]
def render(path,title,desc,body,kind):
    redirect_target=redirects.get(path, (None,None))[0]
    canonical=BASE+url(redirect_target) if redirect_target else BASE+'/'+(path+'/' if path else '')
    social_image=BASE+'/assets/social-share.png'
    social_alt='SASKI Institute | AI understands. SASKI governs.'
    org={'@type':'Organization','@id':BASE+'/#organization','name':'SASKI Institute PBC','url':BASE+'/','logo':BASE+'/assets/institute-logo.png','sameAs':['https://github.com/SASKI-Institute-PBC']}
    entity={'@type':kind,'@id':canonical+'#'+kind.lower(),'name':title.split(' | ')[0],'description':desc,'url':canonical}
    if kind=='Service':
        entity.update(provider={'@id':org['@id']},serviceType=title.split(' | ')[0])
        if path in ['agentic','estate']: entity['image']=BASE+'/assets/'+path+'-logo.png'
    if kind in ['Article','TechArticle']:
        headlines={'ai-attestation':'AI Attestation and Signed Decision Receipts','receipt-anatomy':'Anatomy of a SASKI Agentic Receipt','findings':'Pre-LLM Infrastructure Failures in Production AI Chatbots','founders-story':story_heading}
        personal_article=path=='founders-story' or path.startswith('blog/')
        entity.update(headline=headlines.get(path,title.split(' | ')[0]),author={'@type':'Person','name':'Stephen Calhoun'} if personal_article else {'@id':org['@id']},publisher={'@id':org['@id']},mainEntityOfPage=canonical)
    graph=[org,entity]
    if path=='attestation':
        graph.append({'@type':'FAQPage','@id':canonical+'#faq','mainEntity':[
            {'@type':'Question','name':'What is AI attestation?','acceptedAnswer':{'@type':'Answer','text':'AI attestation is durable evidence about a governed AI interaction or action. In SASKI’s architecture, the record connects a rulebook evaluation to its outcome and reasons so that the decision can be inspected later.'}},
            {'@type':'Question','name':'What is a signed decision receipt?','acceptedAnswer':{'@type':'Answer','text':'A signed decision receipt is a machine-verifiable statement issued at a governance boundary. A valid signature can establish who issued the statement and whether its signed contents changed. It does not, by itself, prove that a later real-world action occurred.'}},
            {'@type':'Question','name':'How is a decision receipt different from an execution receipt?','acceptedAnswer':{'@type':'Answer','text':'A decision receipt records what governance allowed, held, denied, or routed. Execution evidence records what an external system reports actually happened.'}},
            {'@type':'Question','name':'Does SASKI attestation apply only to agent tool calls?','acceptedAnswer':{'@type':'Answer','text':'No. SASKI’s architecture addresses proposed agent actions and human-facing AI interactions, including outcomes that allow, redact, route, hold, or deny a response.'}},
            {'@type':'Question','name':'Which signing algorithms does SASKI use?','acceptedAnswer':{'@type':'Answer','text':'SASKI Agentic signs decision receipts with Ed25519. SASKI SDK decision attestations use HMAC SHA-256 and can add an Ed25519 signature over the same signed fields for public-key verification.'}},
            {'@type':'Question','name':'Can SASKI receipts be verified independently?','acceptedAnswer':{'@type':'Answer','text':'Yes. Agentic and SDK ship offline verification tools. Agentic verifies receipts and audit packages against pinned public keys. The SDK audit report tool verifies chains, HMAC attestations, and Ed25519 signatures. Neither requires a network connection or SASKI account. The sample receipts, test vectors, and verifier are public at https://github.com/SASKI-Institute-PBC/saski-receipts.'}}
        ]})
    schema=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False)
    navhtml=''.join(f'<a href="{url(p)}"'+(' aria-current="page"' if p==path else '')+f'>{n}</a>' for p,n in nav[:5])
    navhtml+='<details class="nav-menu"><summary>Resources</summary><div><a href="'+url('findings')+'">Findings</a><a href="'+url('ai-news')+'">AI News</a><a href="'+url('illustrations')+'">Illustrations</a><a href="'+url('tokenator')+'">Tokenator</a><a href="'+url('press')+'">Press</a></div></details>'
    navhtml+='<details class="nav-menu"><summary>About</summary><div><a href="'+url('about')+'">About</a><a href="'+url('founders-story')+'">Founder’s Story</a></div></details>'
    analytics_ui = ''
    analytics_manage = ''
    if PUBLIC and GA_ID and path not in UNLISTED_PATHS:
        analytics_ui = f'''<script>window.SASKI_GA_ID={json.dumps(GA_ID)};</script><aside class="consent-banner" data-analytics-consent role="dialog" aria-labelledby="analytics-title" hidden><div><h2 id="analytics-title">Optional analytics</h2><p>We use Google Analytics to understand how people use this site. Analytics loads only if you accept.</p></div><div class="consent-actions"><button type="button" class="text-button" data-consent="declined">Decline</button><button type="button" class="button" data-consent="granted">Accept analytics</button></div></aside>'''
        analytics_manage = '<button type="button" class="footer-choice" data-manage-consent>Analytics choices</button>'
    robots='noindex,nofollow' if path in UNLISTED_PATHS or redirect_target else ('index,follow' if PUBLIC and path!='404' and path not in DRAFT_PATHS else 'noindex,follow')
    contact_assets=f'<link rel="stylesheet" href="{PREFIX}/assets/contact-form.css"><script src="{PREFIX}/assets/contact-form.js" defer></script>' if path=='contact-us' else ''
    redirect_head='' if not redirect_target else f'<meta http-equiv="refresh" content="0; url={url(redirect_target)}"><script>window.location.replace({json.dumps(url(redirect_target))});</script>'
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc,quote=True)}"><link rel="canonical" href="{canonical}"><meta name="robots" content="{robots}"><meta property="og:type" content="{'article' if kind in ['Article','TechArticle'] else 'website'}"><meta property="og:title" content="{html.escape(title,quote=True)}"><meta property="og:description" content="{html.escape(desc,quote=True)}"><meta property="og:url" content="{canonical}"><meta property="og:site_name" content="SASKI Institute"><meta property="og:locale" content="en_US"><meta property="og:image" content="{social_image}"><meta property="og:image:secure_url" content="{social_image}"><meta property="og:image:type" content="image/png"><meta property="og:image:width" content="1734"><meta property="og:image:height" content="907"><meta property="og:image:alt" content="{social_alt}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{html.escape(title,quote=True)}"><meta name="twitter:description" content="{html.escape(desc,quote=True)}"><meta name="twitter:image" content="{social_image}"><meta name="twitter:image:alt" content="{social_alt}"><meta name="theme-color" content="#102b32"><link rel="icon" type="image/png" href="{PREFIX}/assets/institute-logo.png"><link rel="stylesheet" href="{PREFIX}/assets/site.css"><script src="{PREFIX}/assets/site.js" defer></script>{contact_assets}<script type="application/ld+json">{schema}</script></head><body><a class="skip" href="#main">Skip to content</a><header class="site-header"><div class="wrap header-inner"><a class="brand" href="{url()}" aria-label="SASKI Institute home"><img class="institute-logo" src="{PREFIX}/assets/institute-logo.png" alt="SASKI Institute" width="110" height="110"></a><a class="header-title" href="{url()}">SASKI Institute PBC</a><button class="menu-toggle" aria-expanded="false" aria-controls="navigation" hidden>Menu</button><nav id="navigation" aria-label="Main navigation">{navhtml}{link('contact-us','Request a Shadow Replay','nav-cta')}</nav></div></header><main id="main">{body}{'' if path in ['contact-us','404'] or path in DRAFT_PATHS or path in UNLISTED_PATHS else cta()}</main><footer><div class="wrap footer-grid"><div><a class="brand" href="{url()}"><img class="institute-logo" src="{PREFIX}/assets/institute-logo.png" alt="SASKI Institute" width="110" height="110"></a><p>Independent governance.<br> Accountable AI.</p></div><div><h2>Product</h2>{link('saski','SASKI')}{link('replay','SASKI Replay')}{link('solutions','Solutions')}{link('attestation','Attestation')}</div><div><h2>Explore</h2>{link('how-it-works','How it works')}{link('ai-news','AI News')}{link('illustrations','Illustrations')}{link('findings','Findings')}{link('resources','Resources')}{link('tokenator','Tokenator')}</div><div><h2>Institute</h2>{link('about','About')}{link('press','Press & Media')}{link('founders-story',"Founder's Story")}{link('contact-us','Contact')}<a href="https://github.com/SASKI-Institute-PBC">GitHub ↗</a>{analytics_manage}</div></div><div class="wrap footer-bottom"><span>© 2026 SASKI Institute PBC</span><span>AI understands. SASKI governs.</span></div></footer>{analytics_ui}</body></html>'''
OUT.mkdir(exist_ok=True)
for old in OUT.iterdir():
    if old.is_dir(): shutil.rmtree(old)
    else: old.unlink()
shutil.copytree(ROOT/'assets',OUT/'assets')
for path,(title,desc,body,kind) in pages.items():
    dest=OUT/path/'index.html'; dest.parent.mkdir(parents=True,exist_ok=True)
    page=render_truckee(PREFIX,BASE,PUBLIC,GA_ID) if path=='truckee-locals' else render(path,title,desc,body,kind)
    if 'NVIDIA' in page:
        trademarks='© 2026 NVIDIA, the NVIDIA logo, NVIDIA Inception, and NVIDIA OpenShell are trademarks and/or registered trademarks of NVIDIA Corporation in the U.S. and other countries.' if 'NVIDIA OpenShell' in page else '© 2026 NVIDIA, the NVIDIA logo, and NVIDIA Inception are trademarks and/or registered trademarks of NVIDIA Corporation in the U.S. and other countries.'
        page=page.replace('</footer>',f'<p class="wrap nvidia-legal">{trademarks}</p></footer>')
    dest.write_text(page)
for source_path,(target_path,label) in redirects.items():
    target=url(target_path)
    destination=OUT/source_path/'index.html'
    destination.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(label)} | SASKI Institute</title><meta name="robots" content="noindex,follow"><link rel="canonical" href="{BASE}{target}"><meta http-equiv="refresh" content="0; url={target}"><script>window.location.replace({json.dumps(target)});</script></head><body><main><h1>This page has moved</h1><p><a href="{target}">Continue to {html.escape(label)}</a></p></main></body></html>''')
legacy_story=OUT/'believe-even-when-they-dont'/'index.html'
legacy_story.parent.mkdir(parents=True,exist_ok=True)
legacy_story.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Founder’s Story | SASKI Institute</title><meta name="robots" content="noindex,follow"><link rel="canonical" href="{BASE}/founders-story/"><meta http-equiv="refresh" content="0; url={url('founders-story')}"><script>window.location.replace({json.dumps(url('founders-story'))});</script></head><body><main><h1>Founder’s Story</h1><p>This page has moved to <a href="{url('founders-story')}">saski.io/founders-story/</a>.</p></main></body></html>''')
legacy_redirects = {
    'ai-watch': ('resources', 'AI governance resources'),
    'enterprise-ai': ('replay', 'SASKI Replay'),
    'contact': ('contact-us', 'Contact SASKI Institute'),
}
for source_path, (target_path, title) in legacy_redirects.items():
    target = url(target_path)
    destination = OUT/source_path/'index.html'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)} | SASKI Institute</title><meta name="robots" content="noindex,follow"><link rel="canonical" href="{BASE}/{target_path}/"><meta http-equiv="refresh" content="0; url={target}"><style>body{{visibility:hidden}}</style><noscript><style>body{{visibility:visible}}</style></noscript><script>window.location.replace({json.dumps(target)});</script></head><body><main><h1>{html.escape(title)}</h1><p>This page has moved to <a href="{target}">{BASE}/{target_path}/</a>.</p></main></body></html>''')
storybook=OUT/'educators'/'storybook'/'index.html'
storybook.parent.mkdir(parents=True,exist_ok=True)
storybook_tracking = ''
if PUBLIC and GA_ID:
    storybook_tracking = f'''<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script><script>let storybookOpened=false;function openStorybook(){{if(storybookOpened)return;storybookOpened=true;window.location.replace({json.dumps(STORYBOOK_URL)});}}window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config',{json.dumps(GA_ID)},{{send_page_view:false}});gtag('event','page_view',{{page_title:'Educator Storybook',page_location:window.location.href,page_path:'/educators/storybook/',transport_type:'beacon',event_callback:openStorybook,event_timeout:700}});setTimeout(openStorybook,800);</script>'''
else:
    storybook_tracking = f'<script>window.location.replace({json.dumps(STORYBOOK_URL)});</script>'
storybook.write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Educator Storybook | SASKI Institute</title><meta name="robots" content="noindex,follow"><link rel="canonical" href="{BASE}/educators/storybook/"><link rel="preconnect" href="https://www.googletagmanager.com"><style>body{{visibility:hidden}}</style><noscript><style>body{{visibility:visible}}</style></noscript>{storybook_tracking}</head><body><main><h1>SASKI Educator Storybook</h1><p>Opening the storybook. If it does not open automatically, <a href="{html.escape(STORYBOOK_URL,quote=True)}">view it on Google Slides</a>.</p></main></body></html>''')
tiktok=OUT/'tiktok'/'index.html'
tiktok.parent.mkdir(parents=True,exist_ok=True)
tiktok.write_text(f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>Questions About AI Safety? | SASKI Institute</title><meta name="description" content="Questions about AI safety? Ask Stephen Calhoun anything, live."><meta name="robots" content="noindex,follow"><link rel="canonical" href="{BASE}/tiktok/"><meta name="theme-color" content="#09231d"><style>*{{box-sizing:border-box}}html,body{{width:100%;height:100%;margin:0;background:#09231d;overflow:hidden}}body{{font-family:Arial,Helvetica,sans-serif}}main,.presentation{{width:100vw;height:100vh;margin:0;padding:0;border:0;background:#09231d;display:grid;place-items:center;cursor:pointer}}.presentation:focus-visible{{outline:4px solid #d6ae56;outline-offset:-8px}}img{{display:block;width:100%;height:100%;object-fit:contain}}.visually-hidden{{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}}</style></head><body><main><h1 class="visually-hidden">Questions about AI safety? Ask me anything, live.</h1><button class="presentation" type="button" aria-label="Show the AI safety presentation image full screen"><img src="{PREFIX}/assets/ai-safety-live-tv-16x9.jpg" alt="Questions about AI safety? Ask me anything, live. Live Q and A. mytrusted.ai." width="1920" height="1080"></button></main><script>document.querySelector('.presentation').addEventListener('click',()=>{{if(!document.fullscreenElement)document.documentElement.requestFullscreen?.();}});</script></body></html>''')
shutil.copy2(ROOT/'saski-receipt-sample.html',OUT/'receipt-anatomy'/'index.html')
(OUT/'404.html').write_text(render('404','Page not found | SASKI Institute','The requested page could not be found.',hero('404 / Page not found','Let’s find a better path.','This page may have moved or may not be part of our current site.')+'<div class="wrap section">'+link('','Return to the homepage','text-link')+'</div>','WebPage'))
(OUT/'.nojekyll').touch()
(OUT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+BASE+'/sitemap.xml\n')
(OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+html.escape(BASE+'/'+(p+'/' if p else ''))+'</loc></url>' for p in pages if p not in DRAFT_PATHS and p not in UNLISTED_PATHS and p not in redirects)+'</urlset>\n')
(OUT/'llms.txt').write_text(
    '# SASKI Institute PBC\n\n'
    '> SASKI checks AI messages and actions against signed rulebooks and produces signed decision receipts.\n\n'
    '## Product\n\n'
    f'- [SASKI]({BASE}/saski/): One control pipeline for company AI, covering chat, actions, attestation, and Replay.\n'
    f'- [SASKI Replay]({BASE}/replay/): Run past chat and tool-call logs through the same rulebook on your own machine.\n'
    f'- [Solutions]({BASE}/solutions/): SASKI for financial services and education.\n\n'
    '## Evidence and information\n\n'
    f'- [How SASKI works]({BASE}/how-it-works/)\n'
    f'- [AI attestation and signed decision receipts]({BASE}/attestation/)\n'
    f'- [AI News]({BASE}/ai-news/): Source-based summaries of consequential AI behavior and public accountability.\n'
    f'- [Illustrations]({BASE}/illustrations/): A visual series about AI authority, safety evidence, and attestation.\n'
    f'- [Research findings]({BASE}/findings/)\n'
    f'- [Press and media]({BASE}/press/)\n'
    f'- [Resources]({BASE}/resources/)\n'
    f'- [About SASKI Institute]({BASE}/about/)\n'
    f'- [Contact]({BASE}/contact-us/)\n'
)
qa_path='qa-chat-embed-test-7k3'
qa_widget='''
<script
  src="https://app.livechatai.com/embed.js"
  data-id="cmwwgkg72000xl0084fvh9hth"
  async defer>
</script>
'''
qa_page=OUT/qa_path/'index.html'
qa_page.parent.mkdir(parents=True,exist_ok=True)
qa_page.write_text(f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Internal QA test page</title><link rel="canonical" href="{BASE}/{qa_path}/"><meta name="robots" content="noindex, nofollow"></head><body><main><h1>Internal QA test page</h1></main>{qa_widget}</body></html>''')
retired_copy={
    r'SASKI Agentic':'SASKI',
    r'SASKI SDK':'SASKI',
    r'Enterprise AI Governance':'SASKI governance',
    r'SASKI Estate':'SASKI for smart buildings and estates',
    r'Shadow Mode':'evaluation mode',
    r'coming soon':'available',
    r'in development':'available',
    r'de-risk':'govern',
    r'makes AI safe':'adds signed rulebook checks',
    r'safety middleware':'governance infrastructure',
    r'regulators and insurers':'audit and risk teams',
    r'insurers':'risk teams',
    r'compliance':'rulebook requirements',
    r'exposure':'items for review',
    r'not yet':'not currently',
    r'planned':'described',
    r'roadmap':'future work',
    r'beta':'evaluation',
}
for generated in [*OUT.rglob('*.html'), OUT/'llms.txt', OUT/'sitemap.xml']:
    output=generated.read_text()
    for retired,replacement in retired_copy.items():
        output=re.sub(retired,replacement,output,flags=re.IGNORECASE)
    output=output.replace('—', ',').replace('–', '-').replace('--', '-')
    generated.write_text(output)
print(f'Built {len(pages)} pages + 404 at {BASE}; indexable={PUBLIC}')
