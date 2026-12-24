export type LegalSection = { id: string; h: string; p?: string[]; list?: string[] };
export type LegalDoc = { slug: string; title: string; short: string; summary: string; sections: LegalSection[] };

export const LEGAL: LegalDoc[] = [
  {
    slug: "terms", title: "Terms of use", short: "Terms", summary: "The rules for using Capital Bridge as a visitor, backer or creator.",
    sections: [
      { id: "about", h: "About these terms", p: ["Capital Bridge is an online platform in Nepal where creators publish projects and other people follow, back and pre-order them. These terms are an agreement between you and Capital Bridge. By creating an account or using the site you accept them.", "Capital Bridge is an intermediary. Unless we say so in writing, we are not a party to any arrangement between a creator and a backer."] },
      { id: "eligibility", h: "Who can use Capital Bridge", list: ["You must be at least 18, or have the legal capacity to enter an agreement where you live.", "The information you give us must be accurate and kept up to date.", "You need a verified email address to start a project or post comments."] },
      { id: "accounts", h: "Your account", p: ["You are responsible for your password and for everything that happens under your account. Tell us straight away if you think someone else has accessed it.", "One person may not run several accounts to avoid a suspension or to mislead others."] },
      { id: "creators", h: "If you start a project", list: ["Everything you publish must be true and not misleading, including goals, budgets, milestones, rewards and delivery dates.", "You must have the right to use all text, images and video you upload.", "Every project is reviewed before it goes public. Reviewers may ask for changes or decline a project. Edits to a public project are reviewed again.", "You must keep backers informed with honest updates, and deliver rewards you promise or explain clearly why you cannot.", "You are responsible for following the laws that apply to your project, including permits, taxes and consumer rules."] },
      { id: "backers", h: "If you back or pre-order", p: ["Backing a project supports a creator's plan. It is not a purchase from Capital Bridge and it is not an investment. You do not receive shares, ownership, interest or profit.", "Creators, not Capital Bridge, are responsible for delivering rewards. Projects carry risk, and dates can change."] },
      { id: "payments", h: "Payments and fees", p: ["Online payments are not enabled yet. While that is the case, nothing on the site can charge you, and buttons to back a project stay disabled.", "When payments are switched on through licensed providers, extra payment terms will apply. Any platform or provider fees will be shown to creators before they start and to backers before they pledge."] },
      { id: "content", h: "Your content", p: ["You keep ownership of what you post. You give Capital Bridge a non-exclusive licence to host, display, adapt for formatting and promote that content on and about the platform, for as long as it is on the platform.", "Do not post anything that infringes someone else's rights."] },
      { id: "conduct", h: "Acceptable use", p: ["You agree to follow our Community guidelines and not to publish anything listed in Prohibited projects. You also agree not to:"], list: ["attempt to break, overload or scrape the service;", "use the site to send spam or harass others;", "pretend to be another person or organisation;", "use the platform to collect money for something other than what the project describes."] },
      { id: "moderation", h: "Moderation and suspension", p: ["We may reject, hide or remove a project, comment or account that breaks these terms, puts others at risk, or that we are required by law to act on. Where we can, we will tell you why and how to respond."] },
      { id: "ip", h: "Our content", p: ["The Capital Bridge name, logo, design and software belong to us or our licensors. You may not copy or reuse them without permission."] },
      { id: "liability", h: "Disclaimers and liability", p: ["The platform is provided as it is. We work to keep it available and accurate, but we do not guarantee that it will always be uninterrupted or error-free, or that any project will succeed or deliver.", "To the extent the law allows, Capital Bridge is not liable for losses arising from a creator's actions or a project's outcome, or for indirect or consequential losses. Nothing here limits liability that cannot be limited by law."] },
      { id: "law", h: "Governing law and disputes", p: ["These terms are governed by the laws of Nepal. If we cannot settle a dispute informally, the courts of Nepal will have jurisdiction, unless mandatory law says otherwise."] },
      { id: "changes", h: "Changes to these terms", p: ["We may update these terms as the platform grows. If a change is significant, we will tell you on the site or by email. Using the platform after a change means you accept it."] },
      { id: "contact", h: "Contact", p: ["Questions about these terms can be sent through the Contact page."] },
    ],
  },
  {
    slug: "privacy", title: "Privacy policy", short: "Privacy", summary: "What personal information we collect, why, and the choices you have.",
    sections: [
      { id: "overview", h: "Overview", p: ["This policy explains how Capital Bridge collects, uses and protects personal information when you visit the site, create an account, follow projects, start a project or place a pre-order. We collect only what we need to run the platform."] },
      { id: "collect", h: "What we collect", list: ["Account details: your name, email address and a securely hashed password.", "Project content: text, images, budgets, milestones and rewards you publish. Verification documents you upload for review are kept private.", "Activity: projects you follow, comments, notifications and your pre-orders.", "Delivery details: name, phone and address, only when a reward needs shipping. These are stored encrypted and shown only to the people who need them to fulfil the order.", "Technical data: IP address, browser type, pages requested and security logs."] },
      { id: "use", h: "How we use it", list: ["To create and secure your account and sign you in.", "To review projects, prevent fraud and keep the community safe.", "To show you updates from projects you follow and send service emails such as verification and password reset.", "To fulfil pre-orders and handle refund or support requests.", "To understand how the platform is used and fix problems."] },
      { id: "sharing", h: "Who sees your information", p: ["We do not sell personal information. We share it only when needed:"], list: ["With a creator, your name and delivery details for a reward you ordered from them.", "With service providers that host the platform or send email for us, under confidentiality duties.", "With payment providers, once payments are enabled, to process a transaction.", "With authorities, where the law requires it or to protect people from harm."] },
      { id: "public", h: "What is public", p: ["Your display name appears next to comments and, where you choose to be credited, on projects you support. Your email address is never shown publicly."] },
      { id: "retention", h: "How long we keep it", p: ["We keep account data while your account is active. We keep some records, for example financial and moderation records, for as long as the law or a legitimate dispute requires. After that we delete or anonymise them."] },
      { id: "security", h: "How we protect it", p: ["We use hashed passwords, secure session cookies, request protection against forged forms, access controls for staff, and encryption for sensitive delivery details. No system is perfectly secure, so please use a strong, unique password."] },
      { id: "rights", h: "Your choices and rights", list: ["View and update your details in Account settings.", "Ask for a copy of your data, or for it to be corrected or deleted, through the Contact page.", "Unsubscribe from non-essential emails at any time.", "Follow or unfollow projects whenever you like."] },
      { id: "children", h: "Children", p: ["Capital Bridge is not meant for people under 18, and we do not knowingly collect their information. If you believe a child has given us data, contact us and we will remove it."] },
      { id: "cookies", h: "Cookies", p: ["We use only the cookies the site needs to work. See the Cookie policy for details."] },
      { id: "transfers", h: "Where data is stored", p: ["Our providers may store data outside Nepal. When that happens, we take reasonable steps to keep it protected."] },
      { id: "changes", h: "Changes to this policy", p: ["We will post updates here and, for significant changes, tell you directly."] },
    ],
  },
  {
    slug: "cookies", title: "Cookie policy", short: "Cookies", summary: "The small files and storage the site uses, and why.",
    sections: [
      { id: "what", h: "What cookies are", p: ["Cookies are small text files saved in your browser. Similar technologies, such as local and session storage, serve the same purpose."] },
      { id: "essential", h: "Essential (always on)", p: ["These make the site work and cannot be switched off:"], list: ["A session cookie that keeps you signed in.", "A security cookie that protects forms against forged requests.", "A record of your cookie choice, so we do not ask you on every visit.", "Whether you have already seen the welcome tour, so we only show it once."] },
      { id: "preferences", h: "Preferences (optional)", p: ["Remember small choices so you do not have to repeat them, for example that you closed the announcement bar. If you turn this off, those choices are forgotten when you leave."] },
      { id: "analytics", h: "Analytics (optional, off by default)", p: ["Analytics would help us understand which pages are useful so we can improve them. We do not collect analytics today. If we add it, it will stay off until you allow it, and we will update this page first."] },
      { id: "ads", h: "Advertising (not used)", p: ["We do not use advertising cookies and we do not track you across other sites."] },
      { id: "control", h: "Your control", p: ["When you first visit, you can accept all, keep only essential cookies, or choose. You can change your mind at any time with Cookie settings in the footer. You can also clear or block cookies in your browser, but blocking essential cookies means you cannot sign in."] },
    ],
  },
  {
    slug: "refunds", title: "Refund and cancellation policy", short: "Refunds", summary: "How refunds and cancellations will work once payments are enabled.",
    sections: [
      { id: "status", h: "Current status", p: ["Online payments are not enabled yet, so no pledge or pre-order can be paid today and there is nothing to refund. This page explains how refunds will work when payments go live."] },
      { id: "nature", h: "What a pledge is", p: ["A pledge supports a creator's plan. It is not a purchase from Capital Bridge. Creators are responsible for delivering what they promise."] },
      { id: "eligible", h: "When you can ask for a refund", list: ["You were charged more than once for the same pledge.", "The project was cancelled or removed before the reward was delivered.", "The creator did not deliver by the estimated date and has not given a credible update.", "The reward was substantially different from its description.", "You believe the payment was made without your authority."] },
      { id: "how", h: "How to ask", p: ["Open a support request from your dashboard or use the Contact page. Include your order reference and a short description. Every request is reviewed by a person, and refunds that move money need an approved decision before they are issued."] },
      { id: "timing", h: "Timing", p: ["We will tell you what to expect when you submit a request. Once a refund is approved, the time it takes to reach you depends on your bank or payment provider."] },
      { id: "cancel", h: "Cancelling a pledge", p: ["Whether you can cancel a pledge depends on the project's stage and when the payment is collected. The rules for each project will be shown before you pledge."] },
    ],
  },
  {
    slug: "guidelines", title: "Community guidelines", short: "Guidelines", summary: "How we expect creators and backers to treat each other.",
    sections: [
      { id: "respect", h: "Be respectful", list: ["Disagree with ideas, not people.", "No harassment, threats, hate speech or discrimination.", "Do not share anyone's private information."] },
      { id: "honest", h: "Be honest", list: ["Creators: describe your project, budget and timeline truthfully, and update backers when things change.", "Backers: ask real questions and leave honest feedback.", "No fake accounts, fake comments or paid praise."] },
      { id: "comments", h: "Keep comments useful", p: ["Comments are for questions, feedback and encouragement. Spam, adverts and off-topic posts will be removed."] },
      { id: "report", h: "Reporting a problem", p: ["Use Report on a comment, or contact support from your account, if something looks wrong. A moderator will look at it."] },
      { id: "action", h: "What happens next", p: ["Depending on how serious a problem is, we may remove content, pause a project or suspend an account. Serious or repeated breaches can lead to a permanent ban."] },
    ],
  },
  {
    slug: "prohibited", title: "Prohibited projects", short: "Prohibited", summary: "What cannot be listed on Capital Bridge.",
    sections: [
      { id: "intro", h: "Why this list exists", p: ["Every project is reviewed before it goes public. The following will not be approved, and may be removed at any time."] },
      { id: "illegal", h: "Illegal or dangerous", list: ["Anything that is against the law in Nepal.", "Weapons, explosives and hazardous materials.", "Illegal drugs and drug equipment.", "Anything that puts people or animals at serious risk."] },
      { id: "financial", h: "Financial schemes", list: ["Offers of shares, profit, interest or returns on money.", "Pyramid, Ponzi or multi-level schemes.", "Lending, gambling, lotteries and raffles."] },
      { id: "misleading", h: "Misleading or harmful", list: ["Projects that misrepresent who is behind them or what the money is for.", "Medical, health or financial claims that cannot be supported.", "Content that is hateful, sexually explicit, or exploits or endangers children."] },
      { id: "rights", h: "Other people's rights", list: ["Projects that copy someone else's work or use their name or brand without permission.", "Projects collecting money for another person without their consent."] },
      { id: "other", h: "Not accepted at this time", list: ["Fundraising for political parties or election campaigns.", "Projects that need a licence or permit the creator cannot show."] },
    ],
  },
  {
    slug: "about", title: "About Capital Bridge", short: "About", summary: "A place for people in Nepal to bring projects to life.",
    sections: [
      { id: "mission", h: "Why we exist", p: ["Good projects in Nepal, from a village library to a clinic refit, often stall because people do not know how to reach backers or do not trust where money would go. Capital Bridge is a place to share a plan in the open, get it checked, and gather people around it."] },
      { id: "how", h: "How it works", list: ["Creators describe a project with a goal, budget, milestones and rewards.", "A reviewer checks the details and can ask for changes before it goes live.", "People follow, back and pre-order, and creators post updates as they build."] },
      { id: "principles", h: "What we believe", list: ["Trust comes from showing the plan, not only the pitch.", "Reviewing before listing protects backers and honest creators.", "Local projects deserve local tools, language and currency."] },
      { id: "not", h: "What we are not", p: ["Capital Bridge is not a bank and not an investment platform. Backing a project does not give you shares or returns. Online payments are not enabled yet; until they are, you can follow projects and creators can prepare theirs."] },
      { id: "team", h: "The team", p: ["Capital Bridge was designed and built by two developers. You can meet them on the Developer page."] },
    ],
  },
];

export const LEGAL_BY_SLUG = Object.fromEntries(LEGAL.map((d) => [d.slug, d])) as Record<string, LegalDoc>;
