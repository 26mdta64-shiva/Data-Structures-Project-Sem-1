from data_structures import GraphAdjList

BLOOD_TYPES = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]

DONOR_TO_RECIPIENT = {
    "O-":  ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"],
    "O+":  ["O+", "A+", "B+", "AB+"],
    "A-":  ["A-", "A+", "AB-", "AB+"],
    "A+":  ["A+", "AB+"],
    "B-":  ["B-", "B+", "AB-", "AB+"],
    "B+":  ["B+", "AB+"],
    "AB-": ["AB-", "AB+"],
    "AB+": ["AB+"],
}


def build_compatibility_graph():
    graph = GraphAdjList()
    for donor, recipients in DONOR_TO_RECIPIENT.items():
        for recipient in recipients:
            graph.add_edge(donor, recipient)
    return graph


def reverse_compatibility_lookup(recipient_type):
    compatible = []
    for donor, recipients in DONOR_TO_RECIPIENT.items():
        if recipient_type in recipients:
            compatible.append(donor)
    return compatible