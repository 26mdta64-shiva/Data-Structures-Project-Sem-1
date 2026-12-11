import re

from compatibility import BLOOD_TYPES, DONOR_TO_RECIPIENT
from data_structures import Stack

DEFAULT_ELIGIBILITY_EXPR = "H >= 12.5 and D >= 90"

OPERATORS = {
    "or": 1,
    "and": 2,
    "==": 3,
    "!=": 3,
    ">=": 3,
    "<=": 3,
    ">": 3,
    "<": 3,
    "+": 4,
    "-": 4,
    "*": 5,
    "/": 5,
}
COMPARISON_OPERATORS = {"==", "!=", ">=", "<=", ">", "<"}
UNARY_OPERATORS = {"u+", "u-"}
TOKEN_PATTERN = re.compile(
    r"\s*((?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|"
    r"[A-Za-z_][A-Za-z0-9_]*|>=|<=|==|!=|[()+\-*/<>])"
)


def precedence(op):
    if op in UNARY_OPERATORS:
        return 6
    return OPERATORS.get(op, -1)


def is_number(token):
    try:
        float(token)
        return True
    except ValueError:
        return False


def tokenize(expr):
    if not isinstance(expr, str):
        raise ValueError("Eligibility expression must be text.")

    tokens = []
    position = 0
    while position < len(expr):
        if expr[position:].isspace():
            break
        match = TOKEN_PATTERN.match(expr, position)
        if match is None:
            raise ValueError(
                f"Unexpected character {expr[position]!r} at position {position}."
            )
        tokens.append(match.group(1))
        position = match.end()
    return tokens


def _record_stack_event(trace, phase, token, operation, stack, output, detail):
    if trace is not None:
        trace.append(
            {
                "phase": phase,
                "token": token,
                "operation": operation,
                "stack": tuple(stack._items),
                "output": tuple(output),
                "values": (),
                "detail": detail,
            }
        )


def infix_to_postfix(expr, trace=None):
    output = []
    stack = Stack()
    tokens = tokenize(expr)
    if not tokens:
        raise ValueError("Eligibility expression cannot be empty.")

    expects_operand = True
    comparison_since_logic = [False]

    for token in tokens:
        source_token = token
        if is_number(token) or (
            token not in OPERATORS and token not in {"(", ")"}
        ):
            if not expects_operand:
                raise ValueError(f"Missing operator before {token!r}.")
            output.append(token)
            expects_operand = False
            _record_stack_event(
                trace, "conversion", source_token, "emit operand",
                stack, output, f"Append {token!r} to postfix output.",
            )
        elif token == "(":
            if not expects_operand:
                raise ValueError("Missing operator before '('.")
            stack.push(token)
            comparison_since_logic.append(False)
            expects_operand = True
            _record_stack_event(
                trace, "conversion", source_token, "push",
                stack, output, "Push opening parenthesis onto operator stack.",
            )
        elif token == ")":
            if expects_operand:
                raise ValueError("Missing operand before ')'.")
            while not stack.is_empty() and stack.peek() != "(":
                popped = stack.pop()
                output.append(popped)
                _record_stack_event(
                    trace, "conversion", source_token, "pop",
                    stack, output, f"Pop {popped!r} to postfix output.",
                )
            if stack.is_empty():
                raise ValueError("Mismatched closing parenthesis.")
            stack.pop()
            _record_stack_event(
                trace, "conversion", source_token, "pop",
                stack, output, "Discard the matching opening parenthesis.",
            )
            group_has_comparison = comparison_since_logic.pop()
            if group_has_comparison:
                comparison_since_logic[-1] = True
            expects_operand = False
        elif token in OPERATORS:
            if expects_operand:
                if token in {"+", "-"}:
                    token = "u+" if token == "+" else "u-"
                else:
                    raise ValueError(f"Operator {token!r} is missing a left operand.")
            else:
                if token in COMPARISON_OPERATORS:
                    if comparison_since_logic[-1]:
                        raise ValueError(
                            "Chained comparisons are not supported; "
                            "join separate comparisons with 'and' or 'or'."
                        )
                    comparison_since_logic[-1] = True
                elif token in {"and", "or"}:
                    comparison_since_logic[-1] = False
                expects_operand = True

            while (
                not stack.is_empty()
                and (
                    stack.peek() in OPERATORS
                    or stack.peek() in UNARY_OPERATORS
                )
                and (
                    precedence(stack.peek()) > precedence(token)
                    or (
                        precedence(stack.peek()) == precedence(token)
                        and token not in UNARY_OPERATORS
                    )
                )
            ):
                popped = stack.pop()
                output.append(popped)
                _record_stack_event(
                    trace, "conversion", source_token, "pop",
                    stack, output, f"Pop {popped!r} to postfix output.",
                )
            stack.push(token)
            _record_stack_event(
                trace, "conversion", source_token, "push",
                stack, output, f"Push operator {token!r}.",
            )

    if expects_operand:
        raise ValueError("Eligibility expression ends with a missing operand.")
    while not stack.is_empty():
        operator = stack.pop()
        if operator == "(":
            raise ValueError("Mismatched opening parenthesis.")
        output.append(operator)
        _record_stack_event(
            trace, "conversion", operator, "pop",
            stack, output, f"Pop remaining operator {operator!r}.",
        )

    _record_stack_event(
        trace, "conversion", "END", "complete",
        stack, output, "Infix-to-postfix conversion completed.",
    )
    return output


def evaluate_postfix(postfix_tokens, context, trace=None):
    value_stack = Stack()

    for token in postfix_tokens:
        if token in UNARY_OPERATORS:
            if value_stack.is_empty():
                raise ValueError(f"Unary operator {token!r} is missing an operand.")
            value = value_stack.pop()
            if trace is not None:
                trace.append(
                    {
                        "phase": "evaluation",
                        "token": token,
                        "operation": "pop",
                        "stack": (),
                        "output": tuple(postfix_tokens),
                        "values": tuple(value_stack._items),
                        "detail": f"Pop operand {value!r} for unary operation.",
                    }
                )
            result = value if token == "u+" else -value
            value_stack.push(result)
            if trace is not None:
                trace.append(
                    {
                        "phase": "evaluation",
                        "token": token,
                        "operation": "push",
                        "stack": (),
                        "output": tuple(postfix_tokens),
                        "values": tuple(value_stack._items),
                        "detail": f"Push unary result {result!r}.",
                    }
                )
            continue

        if token in OPERATORS:
            if len(value_stack) < 2:
                raise ValueError(f"Operator {token!r} is missing an operand.")
            right = value_stack.pop()
            if trace is not None:
                trace.append(
                    {
                        "phase": "evaluation",
                        "token": token,
                        "operation": "pop",
                        "stack": (),
                        "output": tuple(postfix_tokens),
                        "values": tuple(value_stack._items),
                        "detail": f"Pop right operand {right!r}.",
                    }
                )
            left = value_stack.pop()
            if trace is not None:
                trace.append(
                    {
                        "phase": "evaluation",
                        "token": token,
                        "operation": "pop",
                        "stack": (),
                        "output": tuple(postfix_tokens),
                        "values": tuple(value_stack._items),
                        "detail": f"Pop left operand {left!r}.",
                    }
                )

            if token == "+":
                result = left + right
            elif token == "-":
                result = left - right
            elif token == "*":
                result = left * right
            elif token == "/":
                if right == 0:
                    raise ValueError("Division by zero in eligibility expression.")
                result = left / right
            elif token == ">=":
                result = left >= right
            elif token == "<=":
                result = left <= right
            elif token == ">":
                result = left > right
            elif token == "<":
                result = left < right
            elif token == "==":
                result = left == right
            elif token == "!=":
                result = left != right
            elif token == "and":
                result = bool(left) and bool(right)
            elif token == "or":
                result = bool(left) or bool(right)
            value_stack.push(result)
            if trace is not None:
                trace.append(
                    {
                        "phase": "evaluation",
                        "token": token,
                        "operation": "push",
                        "stack": (),
                        "output": tuple(postfix_tokens),
                        "values": tuple(value_stack._items),
                        "detail": (
                            f"Evaluate {left!r} {token} {right!r} → "
                            f"{result!r}; push result."
                        ),
                    }
                )
        else:
            if is_number(token):
                value = float(token)
            else:
                if token not in context:
                    raise ValueError(f"Unknown variable {token!r}.")
                value = context[token]
            value_stack.push(value)
            if trace is not None:
                trace.append(
                    {
                        "phase": "evaluation",
                        "token": token,
                        "operation": "push",
                        "stack": (),
                        "output": tuple(postfix_tokens),
                        "values": tuple(value_stack._items),
                        "detail": f"Push operand {value!r} onto value stack.",
                    }
                )

    if len(value_stack) != 1:
        raise ValueError("Eligibility expression does not produce one result.")
    result = value_stack.pop()
    if trace is not None:
        trace.append(
            {
                "phase": "evaluation",
                "token": "END",
                "operation": "pop",
                "stack": (),
                "output": tuple(postfix_tokens),
                "values": tuple(value_stack._items),
                "detail": f"Pop final result {result!r}.",
            }
        )
    return result


def evaluate_eligibility(
    hemoglobin,
    days_since_last_donation,
    expr=DEFAULT_ELIGIBILITY_EXPR,
    trace=None,
):
    context = {
        "H": hemoglobin,
        "D": days_since_last_donation,
    }
    conversion_trace = [] if trace is not None else None
    postfix = infix_to_postfix(expr, conversion_trace)
    if trace is not None:
        trace.extend(conversion_trace)
    result = evaluate_postfix(postfix, context, trace)

    return {
        "expression": expr,
        "postfix": postfix,
        "context": context,
        "eligible": bool(result),
    }


def linear_search_donors_by_name(donors, target_name):
    steps = []
    matches = []
    normalized_target = target_name.strip().lower()

    for index, donor in enumerate(donors):
        matched = donor.name.strip().lower() == normalized_target
        steps.append(
            {
                "step": index + 1,
                "index": index,
                "donor_id": donor.donor_id,
                "checked_value": donor.name,
                "matched": matched,
                "comparison_count": index + 1,
                "detail": (
                    "Match; continue because this search reports all exact "
                    "name matches."
                    if matched
                    else "No match; continue to the next donor."
                ),
            }
        )
        if matched:
            matches.append(donor)

    return {
        "matches": matches,
        "steps": steps,
        "comparisons": len(steps),
    }


def donor_sort_key(donor, sort_by="hemoglobin"):
    if sort_by == "hemoglobin":
        value = donor.hemoglobin
    elif sort_by == "donation_count":
        value = donor.history.count_iterative()
    elif sort_by == "name":
        value = donor.name.lower()
    else:
        value = donor.donor_id.lower()

    return value


def merge_sort_donors(donors, sort_by="hemoglobin", reverse=False):
    if len(donors) <= 1:
        return donors[:]

    mid = len(donors) // 2
    left = merge_sort_donors(donors[:mid], sort_by, reverse)
    right = merge_sort_donors(donors[mid:], sort_by, reverse)
    return _merge_donors(left, right, sort_by, reverse)


def merge_sort_donors_with_trace(donors, sort_by="hemoglobin", reverse=False):
    steps = []
    next_step = 1
    comparisons = 0
    merge_operations = 0

    def sort(items):
        nonlocal next_step, comparisons, merge_operations
        if len(items) <= 1:
            return items[:]

        mid = len(items) // 2
        steps.append(
            {
                "step": next_step,
                "operation": "split",
                "input": items[:],
                "left": items[:mid],
                "right": items[mid:],
                "merged": [],
                "comparisons": comparisons,
                "merge_operations": merge_operations,
                "detail": f"Split {len(items)} item(s) into left and right halves.",
            }
        )
        next_step += 1
        left = sort(items[:mid])
        right = sort(items[mid:])
        merged = []
        left_index = 0
        right_index = 0
        while left_index < len(left) and right_index < len(right):
            comparisons += 1
            left_key = donor_sort_key(left[left_index], sort_by)
            right_key = donor_sort_key(right[right_index], sort_by)
            take_left = left_key <= right_key if not reverse else left_key >= right_key
            chosen = left[left_index] if take_left else right[right_index]
            steps.append(
                {
                    "step": next_step,
                    "operation": "compare",
                    "input": items[:],
                    "left": left[:],
                    "right": right[:],
                    "merged": merged[:],
                    "comparisons": comparisons,
                    "merge_operations": merge_operations,
                    "detail": (
                        f"Compare {left_key!r} with {right_key!r}; "
                        f"append {chosen.donor_id} from "
                        f"{'left' if take_left else 'right'} half."
                    ),
                }
            )
            next_step += 1
            if take_left:
                merged.append(left[left_index])
                left_index += 1
            else:
                merged.append(right[right_index])
                right_index += 1
        merged.extend(left[left_index:])
        merged.extend(right[right_index:])
        merge_operations += 1
        steps.append(
            {
                "step": next_step,
                "operation": "merge",
                "input": items[:],
                "left": left[:],
                "right": right[:],
                "merged": merged[:],
                "comparisons": comparisons,
                "merge_operations": merge_operations,
                "detail": "Append any remaining items and complete this merge.",
            }
        )
        next_step += 1
        return merged

    sorted_items = sort(donors)
    return {
        "items": sorted_items,
        "steps": steps,
        "comparisons": comparisons,
        "merge_operations": merge_operations,
        "original": donors[:],
    }


def _merge_donors(left, right, sort_by, reverse):
    merged = []
    i = j = 0

    while i < len(left) and j < len(right):
        left_key = donor_sort_key(left[i], sort_by)
        right_key = donor_sort_key(right[j], sort_by)
        condition = left_key <= right_key if not reverse else left_key >= right_key

        if condition:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def binary_search_donors_by_key(sorted_items, target_key):
    if any(
        sorted_items[index][0] > sorted_items[index + 1][0]
        for index in range(len(sorted_items) - 1)
    ):
        raise ValueError("Binary search requires keys sorted in ascending order.")

    left = 0
    right = len(sorted_items) - 1
    steps = []

    while left <= right:
        mid = (left + right) // 2
        mid_key, mid_donor = sorted_items[mid]

        steps.append(
            {
                "left": left,
                "right": right,
                "low": left,
                "high": right,
                "mid": mid,
                "mid_key": mid_key,
                "decision": "match" if mid_key == target_key else (
                    "go_right" if mid_key < target_key else "go_left"
                ),
                "detail": (
                    f"Compare midpoint key {mid_key!r} with target "
                    f"{target_key!r}."
                ),
            }
        )

        if mid_key == target_key:
            return {
                "found": True,
                "item": mid_donor,
                "index": mid,
                "steps": steps,
                "comparisons": len(steps),
            }

        if mid_key < target_key:
            left = mid + 1
        else:
            right = mid - 1

    return {
        "found": False,
        "item": None,
        "index": -1,
        "steps": steps,
        "comparisons": len(steps),
    }


def quick_sort_requests_with_trace(requests, sort_by="urgency", reverse=True):
    steps = []
    next_step = 1
    comparisons = 0

    def sort(items):
        nonlocal next_step, comparisons
        if len(items) <= 1:
            steps.append(
                {
                    "step": next_step,
                    "operation": "base_case",
                    "pivot": items[0] if items else None,
                    "current": items[:],
                    "less": [],
                    "equal": items[:],
                    "greater": [],
                    "merged": items[:],
                    "comparisons": comparisons,
                    "detail": (
                        "No partition is needed for an empty or single-item "
                        "subarray."
                    ),
                }
            )
            next_step += 1
            return items[:]

        pivot = items[len(items) // 2]
        pivot_key = request_sort_key(pivot, sort_by)
        less = []
        equal = []
        greater = []

        for request in items:
            comparisons += 1
            current_key = request_sort_key(request, sort_by)
            if current_key < pivot_key:
                less.append(request)
                group = "less"
            elif current_key > pivot_key:
                greater.append(request)
                group = "greater"
            else:
                equal.append(request)
                group = "equal"
            steps.append(
                {
                    "step": next_step,
                    "operation": "compare",
                    "pivot": pivot,
                    "current": items[:],
                    "current_item": request,
                    "less": less[:],
                    "equal": equal[:],
                    "greater": greater[:],
                    "merged": [],
                    "comparisons": comparisons,
                    "detail": (
                        f"Compare {request_sort_key(request, sort_by)!r} with "
                        f"pivot key {pivot_key!r}; place "
                        f"{request.request_id} in {group} group."
                    ),
                }
            )
            next_step += 1

        if reverse:
            ordered = sort(greater) + equal + sort(less)
        else:
            ordered = sort(less) + equal + sort(greater)

        steps.append(
            {
                "step": next_step,
                "operation": "combine",
                "pivot": pivot,
                "current": items[:],
                "less": less[:],
                "equal": equal[:],
                "greater": greater[:],
                "merged": ordered[:],
                "comparisons": comparisons,
                "detail": "Recursively sort outer groups and concatenate them.",
            }
        )
        next_step += 1
        return ordered

    sorted_items = sort(requests)
    return {
        "items": sorted_items,
        "steps": steps,
        "comparisons": comparisons,
        "original": requests[:],
    }


def request_sort_key(request, sort_by="urgency"):
    if sort_by == "urgency":
        return request.urgency_score()
    if sort_by == "units":
        return request.units_required
    if sort_by == "requested_at":
        return request.requested_at
    return request.request_id


def quick_sort_requests(requests, sort_by="urgency", reverse=True):
    if len(requests) <= 1:
        return requests[:]

    pivot = requests[len(requests) // 2]
    pivot_key = request_sort_key(pivot, sort_by)

    less = []
    equal = []
    greater = []

    for req in requests:
        current_key = request_sort_key(req, sort_by)
        if current_key < pivot_key:
            less.append(req)
        elif current_key > pivot_key:
            greater.append(req)
        else:
            equal.append(req)

    if reverse:
        return (
            quick_sort_requests(greater, sort_by, reverse)
            + equal
            + quick_sort_requests(less, sort_by, reverse)
        )

    return (
        quick_sort_requests(less, sort_by, reverse)
        + equal
        + quick_sort_requests(greater, sort_by, reverse)
    )


def available_inventory_from_donations(donors, confirmed_allocations):
    """Return per-blood-group stock after subtracting confirmed allocations."""
    inventory = {blood_type: 0 for blood_type in BLOOD_TYPES}
    for donor in donors:
        if donor.blood_type not in inventory:
            raise ValueError(f"Unsupported donor blood type: {donor.blood_type!r}.")
        for record in donor.history.to_list():
            units = record.units
            if isinstance(units, bool) or not isinstance(units, int) or units < 0:
                raise ValueError("Donation unit quantities must be non-negative integers.")
            inventory[donor.blood_type] += units

    allocated = {blood_type: 0 for blood_type in BLOOD_TYPES}
    for allocation in confirmed_allocations.values():
        if not isinstance(allocation, dict):
            raise ValueError("Confirmed allocation data has an invalid entry.")
        recipient_type = allocation.get("blood_type")
        sources = allocation.get("sources")
        units_required = allocation.get("units_required")
        if (
            recipient_type not in BLOOD_TYPES
            or isinstance(units_required, bool)
            or not isinstance(units_required, int)
            or units_required <= 0
            or not isinstance(sources, dict)
        ):
            raise ValueError("Confirmed allocation data has an invalid source list.")
        allocated_for_request = 0
        for blood_type, units in sources.items():
            if blood_type not in allocated:
                raise ValueError(
                    f"Unsupported allocated blood type: {blood_type!r}."
                )
            if recipient_type not in DONOR_TO_RECIPIENT[blood_type]:
                raise ValueError(
                    f"Stored {blood_type} allocation is incompatible with "
                    f"{recipient_type}."
                )
            if isinstance(units, bool) or not isinstance(units, int) or units <= 0:
                raise ValueError(
                    "Allocated unit quantities must be positive integers."
                )
            allocated[blood_type] += units
            allocated_for_request += units
        if allocated_for_request != units_required:
            raise ValueError("Confirmed allocation units do not match the request.")

    for blood_type in BLOOD_TYPES:
        if allocated[blood_type] > inventory[blood_type]:
            raise ValueError(
                f"Confirmed allocations exceed recorded {blood_type} donations."
            )
        inventory[blood_type] -= allocated[blood_type]
    return inventory


def allocate_requests_greedy(requests, inventory, trace=None):
    """Allocate requests in a deterministic urgency-first greedy order.

    The policy is appropriate when the blood bank must make quick, explainable
    decisions that respect urgency and arrival order. It is a priority policy,
    not a globally optimal request-count optimizer: an early request may use
    stock that could have served multiple later requests.

    Each request is either fully allocated or skipped. Compatible donor groups
    with fewer recipient types are consumed first to preserve broadly
    compatible stock where possible.
    """
    if not hasattr(inventory, "get"):
        raise ValueError("Inventory must map blood groups to unit quantities.")

    initial_inventory = {}
    for blood_type in BLOOD_TYPES:
        units = inventory.get(blood_type, 0)
        if isinstance(units, bool) or not isinstance(units, int) or units < 0:
            raise ValueError(
                f"Available {blood_type} units must be a non-negative integer."
            )
        initial_inventory[blood_type] = units

    unique_ids = set()
    for request in requests:
        request_id = getattr(request, "request_id", "")
        normalized_id = request_id.strip().casefold() if isinstance(request_id, str) else ""
        if not normalized_id:
            raise ValueError("Request IDs must be non-empty text.")
        if normalized_id in unique_ids:
            raise ValueError("Request IDs must be unique.")
        unique_ids.add(normalized_id)

        units = request.units_required
        if isinstance(units, bool) or not isinstance(units, int) or units <= 0:
            raise ValueError(
                f"Request {request.request_id} must require a positive integer "
                "number of units."
            )
        if request.blood_type not in BLOOD_TYPES:
            raise ValueError(
                f"Unsupported request blood type: {request.blood_type!r}."
            )
        request.urgency_score()

    ordered_requests = sorted(
        requests,
        key=lambda request: (
            -request.urgency_score(),
            request.requested_at,
            request.request_id.strip().casefold(),
        ),
    )
    remaining_inventory = initial_inventory.copy()
    allocations = {}
    selected = []
    unselected = []
    unselected_reasons = {}
    source_order = sorted(
        DONOR_TO_RECIPIENT,
        key=lambda blood_type: (
            len(DONOR_TO_RECIPIENT[blood_type]),
            BLOOD_TYPES.index(blood_type),
        ),
    )

    for request in ordered_requests:
        compatible_sources = [
            blood_type
            for blood_type in source_order
            if request.blood_type in DONOR_TO_RECIPIENT[blood_type]
        ]
        compatible_available = sum(
            remaining_inventory[blood_type] for blood_type in compatible_sources
        )
        if compatible_available < request.units_required:
            unselected.append(request)
            initial_compatible_available = sum(
                initial_inventory[blood_type]
                for blood_type in compatible_sources
            )
            reason = (
                "Insufficient compatible inventory for the full request."
                if initial_compatible_available < request.units_required
                else "Compatible inventory was used by higher-priority requests."
            )
            unselected_reasons[
                request.request_id.strip().casefold()
            ] = reason
            if trace is not None:
                trace.append(
                    {
                        "request": request,
                        "decision": "Skip",
                        "reason": reason,
                        "compatible_available": compatible_available,
                        "remaining_inventory": remaining_inventory.copy(),
                        "sources": {},
                        "selected_ids": [
                            item.request_id for item in selected
                        ],
                        "unselected_ids": [
                            item.request_id for item in unselected
                        ],
                    }
                )
            continue

        units_left = request.units_required
        request_sources = {}
        for blood_type in compatible_sources:
            units_to_use = min(units_left, remaining_inventory[blood_type])
            if units_to_use:
                request_sources[blood_type] = units_to_use
                remaining_inventory[blood_type] -= units_to_use
                units_left -= units_to_use
            if units_left == 0:
                break

        selected.append(request)
        allocations[request.request_id.strip().casefold()] = request_sources
        if trace is not None:
            trace.append(
                {
                    "request": request,
                    "decision": "Allocate",
                    "reason": "Full request covered by compatible inventory.",
                    "compatible_available": compatible_available,
                    "remaining_inventory": remaining_inventory.copy(),
                    "sources": request_sources.copy(),
                    "selected_ids": [
                        item.request_id for item in selected
                    ],
                    "unselected_ids": [
                        item.request_id for item in unselected
                    ],
                }
            )

    return {
        "selected": selected,
        "unselected": unselected,
        "allocations": allocations,
        "allocated_units": {
            blood_type: initial_inventory[blood_type]
            - remaining_inventory[blood_type]
            for blood_type in BLOOD_TYPES
        },
        "remaining_inventory": remaining_inventory,
        "unselected_reasons": unselected_reasons,
    }