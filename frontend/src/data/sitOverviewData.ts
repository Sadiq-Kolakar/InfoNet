export interface ExternalLinkItem {
  label: string;
  href: string;
}

export interface AwardWinner {
  student: string;
  department: string;
  rank: string;
  cgpa: string;
}

export interface TestimonialItem {
  quote: string;
  author: string;
  department: string;
}

export const SIT_IDENTITY = {
  trust: "Sree Siddaganga Education Society (R)",
  name: "Siddaganga Institute of Technology, Tumakuru",
  addressLine1: "Dr. Sree Sree Sivakumara Swamiji Road",
  addressLine2: "Tumakuru – 572 103, Karnataka, India",
  accreditation:
    'An Autonomous institute affiliated to Visvesvaraya Technological University, Belagavi. Approved by AICTE, New Delhi. Accredited by NAAC with "A++" Grade.',
};

export const SIT_AUDIENCE_LINKS: ExternalLinkItem[] = [
  { label: "Students", href: "https://sit.ac.in/students/" },
  { label: "Alumni", href: "https://sit.ac.in/alumni/" },
  { label: "Contact Us", href: "https://sit.ac.in/contact-us" },
  { label: "Enquire Now", href: "https://sit.ac.in/admission-form/" },
  { label: "Go Green", href: "https://sit.ac.in/green-initiatives/" },
];

export const SIT_QUICK_LINKS: ExternalLinkItem[] = [
  { label: "About SIT", href: "https://sit.ac.in/about/" },
  { label: "Admission", href: "https://sit.ac.in/admission/" },
  { label: "Academics", href: "https://sit.ac.in/academics/" },
  { label: "Campus Life", href: "https://sit.ac.in/campus/" },
  { label: "Departments", href: "https://sit.ac.in/departments/" },
  { label: "Research", href: "https://sit.ac.in/research-and-industry/" },
  { label: "Industry", href: "https://sit.ac.in/industry/" },
  { label: "Placements", href: "https://sit.ac.in/sit-placements/" },
  { label: "NIRF", href: "https://sit.ac.in/nirf-2/" },
];

export const SIT_CENTRAL_FACILITIES_LINKS: ExternalLinkItem[] = [
  { label: "Central Library", href: "https://sit.ac.in/library/" },
  { label: "AICTE IDEA Lab", href: "https://sit.ac.in/aicte-5d-idea-labs/" },
  { label: "Health Centre", href: "https://sit.ac.in/health-centre/" },
  { label: "Hostel", href: "https://sit.ac.in/hostel/" },
  { label: "Centres of Excellence", href: "https://sit.ac.in/coes" },
  { label: "STBI", href: "https://sit.ac.in/tbi/" },
];

export const SIT_RECOGNITIONS: string[] = [
  "NAAC A++",
  "AICTE Approved",
  "NBA Accredited Programs",
  "ISO Certified",
  "NIRF",
  "VTU",
  "NITTTR",
  "Institution of Engineers",
  "ARIIA",
];

export const SIT_STATISTICS: { label: string; value: string }[] = [
  { label: "UG Programs", value: "13" },
  { label: "PG Programs", value: "6" },
  { label: "Research Programs", value: "16" },
  { label: "Placement Rate", value: "More than 90%" },
  { label: "Alumni across 24 countries", value: "42,000+" },
];

export const SIT_COES: ExternalLinkItem[] = [
  { label: "Thin Films Lab", href: "https://sit.ac.in/coes-thin-film-lab" },
  { label: "5G Use Case Lab", href: "https://sit.ac.in/coes-5g-usecase-lab" },
  {
    label: "Automation & Robotics Lab",
    href: "https://sit.ac.in/coes-automation-and-robotics-lab",
  },
  { label: "BIO-INvENT Lab", href: "https://sit.ac.in/coes" },
  {
    label: "Chemistry Research Lab",
    href: "https://sit.ac.in/coes-chem-research-lab",
  },
  { label: "Nanotechnology", href: "https://sit.ac.in/coes-nanotechnology" },
  { label: "MNC TE Care", href: "https://sit.ac.in/coes-mnc-te-care" },
];

export const SIT_ANNOUNCEMENTS: ExternalLinkItem[] = [
  {
    label: "Provisional Time Table for the ODD Semester End Examinations [AY 2026–27]",
    href: "https://sit.ac.in/wp-content/uploads/2026/11/ilovepdf_merged.pdf",
  },
  {
    label: "SITAA - HVAC & False Ceiling Tender Notification",
    href: "https://sit.ac.in/wp-content/uploads/2026/11/SITAA-HVAC-False-Ceiling-Tender-Notification-24-11-2026.pdf",
  },
  {
    label: "Examination Registration for Backlog Courses",
    href: "https://sit.ac.in/wp-content/uploads/2026/11/Examination-Registration-for-Backlog-Courses-27-O.pdf",
  },
  {
    label: "Download Modalities for sanction of the scholarship",
    href: "https://sit.ac.in/wp-content/uploads/2026/10/Scholarship-Application-Circular_with-modalities.pdf",
  },
  {
    label: "Download the scholarship application forms",
    href: "https://sit.ac.in/wp-content/uploads/2026/10/Scholarship-Applications.pdf",
  },
  {
    label: "I-II Semester Syllabus [AY 2026–27]",
    href: "https://sit.ac.in/wp-content/uploads/2026/09/SIT-I-II-Sem-Syllabus-2026-27-Final_compressed.pdf",
  },
  {
    label: "First Year Time Table for the ODD Semester of Academic Year 2026–27",
    href: "https://sit.ac.in/wp-content/uploads/2026/09/I-Sem-TT-2026-27.pdf",
  },
  {
    label: "Seventeenth Graduation Day – Celebrating the Graduating Batch of 2026",
    href: "https://sit.ac.in/wp-content/uploads/2026/09/Seventeenth-Graduation-Day-Invitation.pdf",
  },
  {
    label: "List of Medal / Cash Award Winners for the Year 2025–2026 (UG & PG)",
    href: "https://sit.ac.in/wp-content/uploads/2026/09/Rank-Holders-Aug-2026-UG-PG.pdf",
  },
  {
    label: "Student Induction Programme (SIP 2026) – Schedule for the Academic Year 2026–27",
    href: "https://sit.ac.in/wp-content/uploads/2026/09/SIP-2026-27.pdf",
  },
];

export const UG_AWARD_WINNERS: AwardWinner[] = [
  { student: "Ms. Sowmya T J", department: "Civil Engineering", rank: "I Rank", cgpa: "9.13" },
  { student: "Ms. Tejashree P", department: "Mechanical Engineering", rank: "I Rank", cgpa: "8.97" },
  { student: "Ms. Anitha S", department: "Electrical & Electronics Engineering", rank: "I Rank", cgpa: "9.00" },
  { student: "Ms. Shristi N Akkalkot", department: "Electronics and Communication Engineering", rank: "I Rank", cgpa: "9.68" },
  { student: "Ms. Deeksha Naik", department: "Chemical Engineering", rank: "I Rank", cgpa: "8.68" },
  { student: "Ms. Vinutha B", department: "Electronics and Instrumentation Engineering", rank: "I Rank", cgpa: "9.09" },
  { student: "Ms. Navya Shree H V", department: "Industrial Engineering and Management", rank: "I Rank", cgpa: "9.02" },
  { student: "Mr. Lakshmipathi R", department: "Computer Science and Engineering", rank: "I Rank", cgpa: "9.76" },
  { student: "Mr. Sagara B G", department: "Information Science and Engineering", rank: "I Rank", cgpa: "9.63" },
  { student: "Ms. Harika Reddy S N", department: "Electronics and Telecommunication Engineering", rank: "I Rank", cgpa: "9.07" },
  { student: "Ms. Keerthana Devi P", department: "Biotechnology", rank: "I Rank", cgpa: "8.89" },
  { student: "Ms. Pavithra S", department: "Artificial Intelligence and Data Science", rank: "I Rank", cgpa: "9.37" },
  { student: "Ms. Chaithra H R", department: "CSE (Artificial Intelligence and Machine Learning)", rank: "I Rank", cgpa: "9.30" },
  { student: "Ms. Avantika R", department: "Architecture", rank: "I Rank", cgpa: "9.01" },
];

export const PG_AWARD_WINNERS: AwardWinner[] = [
  { student: "Mr. Ashok Kumar S", department: "Master of Computer Application", rank: "I Rank", cgpa: "9.37" },
  { student: "Ms. Nuthana T S", department: "Master of Business Administration", rank: "I Rank", cgpa: "8.99" },
  { student: "Ms. Gowri M D", department: "M.Tech. Structural Engineering", rank: "I Rank", cgpa: "9.33" },
  { student: "Ms. Pooja C R", department: "M.Tech. VLSI Design and Embedded Systems", rank: "I Rank", cgpa: "9.80" },
  { student: "Ms. Annapurneshwari M U", department: "Master of Computer Application", rank: "I Rank", cgpa: "9.50" },
  { student: "Mr. Darshan Y R", department: "Master of Business Administration", rank: "I Rank", cgpa: "9.34" },
];

export const SIT_TESTIMONIALS: TestimonialItem[] = [
  {
    quote:
      "Thanks to the scholarship, I was able to participate in additional certifications and workshops that added value to my learning. It really opened up new opportunities for me.",
    author: "Sharanya K",
    department: "Information Science",
  },
  {
    quote:
      "Being recognized and supported through this program gave me the confidence to pursue my goals. It's not just financial aid — it's encouragement in its truest form.",
    author: "Faizan M",
    department: "Mechanical Engineering",
  },
  {
    quote:
      "With the help of this scholarship, I was able to focus more on my studies and less on expenses. The process was smooth, and the administration was very supportive throughout.",
    author: "Nikita S",
    department: "Electronics & Communication",
  },
];

export const SIT_FOOTER_SOCIAL: ExternalLinkItem[] = [
  { label: "LinkedIn", href: "https://www.linkedin.com/school/sit-tumkur/posts/?feedView=all" },
  { label: "Facebook", href: "https://www.facebook.com/sitsocialmedia" },
  { label: "Instagram", href: "https://www.instagram.com/sit_tumakuru/" },
  { label: "YouTube", href: "https://youtube.com/@tbisiddagangainstituteofte8455" },
];

export const SIT_FOOTER_PORTALS: ExternalLinkItem[] = [
  { label: "Moodle", href: "https://moodle.sit.ac.in/moodle/" },
  {
    label: "Placement Portal",
    href: "http://icl.sit.ac.in/placement/PlacementServlet?handler=announcementtitle&action=announcementtitle",
  },
  {
    label: "Open Electives Registration",
    href: "http://icl.sit.ac.in/optionals/OptionalsServlet?handler=login&action=getIndexPage",
  },
  { label: "Online Grievance Form", href: "http://erp.sit.ac.in/griv/" },
  { label: "SIMS Faculty", href: "https://sims.sit.ac.in/webfiles/" },
  { label: "SIMS Students / Parents", href: "https://sims.sit.ac.in/parents/" },
  { label: "Pay Fees", href: "https://sit.ac.in/pay-fees/" },
];

export const SIT_FOOTER_INFO: ExternalLinkItem[] = [
  {
    label: "Download Brochure",
    href: "https://sit.ac.in/wp-content/uploads/2026/04/SIT-Brochure.pdf",
  },
  {
    label: "Academic Rules & Regulations for 2026–27",
    href: "https://sit.ac.in/wp-content/uploads/2026/10/Academic_Rules_and_Regulations-2026-27.pdf",
  },
  {
    label: "Cut-off Rank for AY 2025–26",
    href: "https://sit.ac.in/admission/#cut-off",
  },
];
