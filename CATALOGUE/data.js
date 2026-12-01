// Sample data for the front end.
// Until the Flask back end is connected, every page reads its labs and
// requests from here. Later, these will come from the server's JSON files.

// Money is stored in cents (whole numbers), never as dollars with decimals.
// Computers store decimals approximately, so 0.1 + 0.2 gives 0.30000000000000004.
// Whole numbers of cents are always exact.

const CATEGORIES = {
    mechanical: "Mechanical testing",
    materials: "Materials analysis",
    microscopy: "Microscopy & imaging",
    thermal: "Thermal analysis",
    electrical: "Electrical testing",
    surface: "Surface & coatings",
};

const LABS = [
    {
        id: "northshore",
        type: "university",
        city: "Montréal",
        name: "Northshore Materials Characterization Facility",
        summary: "A shared university facility for identifying what materials are made of and how they're structured, open to outside clients between research projects.",
        categories: ["materials", "microscopy"],
        instruments: ["X-ray diffractometer", "FTIR spectrometer", "Scanning electron microscope with EDS", "Optical microscope, 5x to 100x"],
        tests: [
            { name: "XRD phase identification", category: "materials", fromCents: 18000, days: 7 },
            { name: "FTIR polymer identification", category: "materials", fromCents: 12000, days: 5 },
            { name: "SEM imaging with EDS composition", category: "microscopy", fromCents: 32000, days: 10 },
        ],
        sampleInstructions: "Drop off at the facility's reception, weekdays 9 to 4, or mail it with the request ID written on the package.",
    },
    {
        id: "atwater",
        type: "independent",
        city: "Montréal",
        name: "Atwater Mechanical Test Lab",
        summary: "Tensile, compression and fatigue testing for plastics, metals and 3D-printed parts, with fixtures for small and odd-shaped samples.",
        categories: ["mechanical", "thermal"],
        instruments: ["50 kN universal testing machine", "Servo-hydraulic fatigue frame", "Shore and Rockwell hardness testers", "Environmental chamber, -40 to 150 °C"],
        tests: [
            { name: "Tensile test (ASTM D638 / E8)", category: "mechanical", fromCents: 9500, days: 4 },
            { name: "Compression test", category: "mechanical", fromCents: 9000, days: 4 },
            { name: "Fatigue test, up to 1 million cycles", category: "mechanical", fromCents: 65000, days: 14 },
            { name: "Thermal cycling", category: "thermal", fromCents: 30000, days: 12 },
        ],
        sampleInstructions: "Mail samples or drop them off at the loading door. Label each specimen with a number that matches your request.",
    },
    {
        id: "rivesud",
        type: "independent",
        city: "Longueuil",
        name: "Rive-Sud Surface Analysis",
        summary: "Measures coatings, roughness and surface finish, from paint thickness to the texture of machined parts.",
        categories: ["surface", "microscopy"],
        instruments: ["Stylus profilometer", "Optical 3D surface profiler", "Coating thickness gauge", "Digital microscope"],
        tests: [
            { name: "Surface roughness (Ra, Rz)", category: "surface", fromCents: 8000, days: 3 },
            { name: "Coating thickness", category: "surface", fromCents: 7500, days: 3 },
            { name: "Digital microscopy of defects", category: "microscopy", fromCents: 11000, days: 5 },
        ],
        sampleInstructions: "Mail samples in a padded envelope, and protect the surface you want measured.",
    },
    {
        id: "plateau",
        type: "independent",
        city: "Montréal",
        name: "Plateau Electronics Test Bench",
        summary: "Electrical characterization for hardware startups: resistivity, insulation, and how boards behave when they heat up.",
        categories: ["electrical", "thermal"],
        instruments: ["Four-point probe", "Insulation resistance tester", "Precision LCR meter", "Thermal imaging camera"],
        tests: [
            { name: "Sheet resistance (four-point probe)", category: "electrical", fromCents: 8500, days: 3 },
            { name: "Insulation resistance and dielectric strength", category: "electrical", fromCents: 14000, days: 6 },
            { name: "Thermal imaging under load", category: "thermal", fromCents: 12000, days: 4 },
        ],
        sampleInstructions: "Drop off boards in anti-static bags with a short note on how to power them.",
    },
    {
        id: "montroyal",
        type: "university",
        city: "Montréal",
        name: "Mont-Royal Thermal Analysis Core",
        summary: "A university core facility for how materials respond to heat: melting points, glass transitions and decomposition.",
        categories: ["thermal", "materials"],
        instruments: ["Differential scanning calorimeter (DSC)", "Thermogravimetric analyzer (TGA)", "Dynamic mechanical analyzer (DMA)"],
        tests: [
            { name: "DSC: melting and glass transition", category: "thermal", fromCents: 15000, days: 8 },
            { name: "TGA: decomposition and filler content", category: "thermal", fromCents: 14000, days: 8 },
            { name: "DMA: stiffness vs. temperature", category: "materials", fromCents: 26000, days: 12 },
        ],
        sampleInstructions: "Only a few milligrams are needed. Mail samples in a labelled vial or sealed bag.",
    },
    {
        id: "saintlaurent",
        type: "university",
        city: "Laval",
        name: "Saint-Laurent Composites Lab",
        summary: "Testing for fibre-reinforced composites and adhesives, from flexural strength to how well two parts stay bonded.",
        categories: ["mechanical", "surface"],
        instruments: ["100 kN universal testing machine", "Three- and four-point bend fixtures", "Lap-shear fixtures", "Ultrasonic C-scan"],
        tests: [
            { name: "Flexural test (ASTM D790)", category: "mechanical", fromCents: 11000, days: 6 },
            { name: "Adhesive lap-shear strength", category: "mechanical", fromCents: 12500, days: 6 },
            { name: "Ultrasonic scan for delamination", category: "surface", fromCents: 22000, days: 9 },
        ],
        sampleInstructions: "Mail or drop off panels and coupons. Large panels can be cut on site for an extra fee.",
    },
];

// Requests sent to labs, as the lab portal sees them.
const SAMPLE_REQUESTS = [
    {
        id: "r1001", labId: "atwater", status: "requested",
        customer: "Alex Tremblay", organization: "Brightloop Robotics", email: "alex@example.com",
        category: "mechanical", method: "Tensile test to ASTM D638", material: "PETG, 3D printed, 60% infill",
        quantity: 5, deadline: "2026-12-14", budgetCents: 40000, received: "2026-11-23",
        details: "Compare tensile strength of PETG brackets printed flat vs. on edge. Five specimens, room temperature, report UTS and elongation.",
        quote: null, note: "",
    },
    {
        id: "r1002", labId: "atwater", status: "requested",
        customer: "Sam Okafor", organization: "Concordia Formula team", email: "sam@example.com",
        category: "mechanical", method: "Flexural test", material: "Carbon fibre plate, 2 mm",
        quantity: 3, deadline: "2026-12-20", budgetCents: null, received: "2026-11-24",
        details: "Check stiffness of the plate we use for the chassis floor before the competition.",
        quote: null, note: "",
    },
    {
        id: "r1003", labId: "atwater", status: "quoted",
        customer: "Alex Tremblay", organization: "Brightloop Robotics", email: "alex@example.com",
        category: "mechanical", method: "Compression test", material: "Aluminium 6061 tube",
        quantity: 3, deadline: "2026-12-10", budgetCents: null, received: "2026-11-18",
        details: "Find the load at which our tube buckles, three repeats at room temperature.",
        quote: { totalCents: 31000, days: 5 }, note: "Price covers three specimens and a short report.",
    },
    {
        id: "r1004", labId: "atwater", status: "accepted",
        customer: "Priya Nair", organization: "Northpeak Outdoor Gear", email: "priya@example.com",
        category: "thermal", method: "Thermal cycling, -20 to 60 °C", material: "Nylon buckle",
        quantity: 10, deadline: "2026-12-18", budgetCents: 50000, received: "2026-11-15",
        details: "200 cycles between -20 and 60 °C, then check the buckles for cracks.",
        quote: { totalCents: 42000, days: 12 }, note: "",
    },
    {
        id: "r1005", labId: "atwater", status: "delivered",
        customer: "Alex Tremblay", organization: "Brightloop Robotics", email: "alex@example.com",
        category: "mechanical", method: "Tensile test to ASTM D638", material: "PLA, 3D printed, 40% infill",
        quantity: 3, deadline: "2026-11-20", budgetCents: null, received: "2026-11-05",
        details: "Compare tensile strength of our printed brackets against the datasheet value.",
        quote: { totalCents: 28500, days: 4 }, note: "",
        results: "Mean ultimate tensile strength: 41.8 MPa (SD 1.2 MPa). Elongation at break: 4.1%.",
    },
    {
        id: "r2001", labId: "northshore", status: "requested",
        customer: "Alex Tremblay", organization: "Brightloop Robotics", email: "alex@example.com",
        category: "materials", method: "FTIR polymer identification", material: "Unknown grey plastic housing",
        quantity: 1, deadline: "2026-12-12", budgetCents: null, received: "2026-11-22",
        details: "Identify which polymer a supplier's housing is made of so we can match it.",
        quote: null, note: "",
    },
];

// Demo accounts for the sign-in pages. A placeholder until Flask handles
// sign-in on the server: never put real passwords in front-end code, since
// anyone can read it with "View source".
const DEMO_ACCOUNTS = [
    { role: "customer", email: "alex@example.com", password: "openlab-demo", name: "Alex Tremblay" },
    { role: "lab", email: "atwater@example.com", password: "openlab-lab-demo", name: "Atwater lab manager", labId: "atwater" },
    { role: "lab", email: "northshore@example.com", password: "openlab-lab-demo", name: "Northshore facility manager", labId: "northshore" },
];

// Turns cents into text: 123456 becomes "$1,234.56".
function formatMoney(cents) {
    const dollars = Math.floor(cents / 100).toLocaleString("en-CA");
    const rest = String(cents % 100).padStart(2, "0");
    return `$${dollars}.${rest}`;
}

// Like formatMoney, but drops ".00": 9000 becomes "$90".
function formatMoneyShort(cents) {
    return cents % 100 === 0 ? `$${(cents / 100).toLocaleString("en-CA")}` : formatMoney(cents);
}

// The lowest starting price and fastest turnaround across a lab's tests.
function startingPrice(lab) {
    return Math.min(...lab.tests.map((test) => test.fromCents));
}

function fastestDays(lab) {
    return Math.min(...lab.tests.map((test) => test.days));
}

// Turns "2026-12-14" into "Dec 14, 2026".
function formatDate(isoDate) {
    // Adding a time stops the browser reading the date as midnight UTC,
    // which shows the previous day in time zones west of London.
    const date = new Date(isoDate + "T12:00:00");
    return date.toLocaleDateString("en-CA", { month: "short", day: "numeric", year: "numeric" });
}

// Creates an element with an optional class and text.
// textContent always shows text as plain text, never as HTML.
function el(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
}
