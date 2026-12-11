# Veracross API v3 Python Library

[![PyPI Downloads](https://static.pepy.tech/personalized-badge/veracross-api3?period=total&units=INTERNATIONAL_SYSTEM&left_color=BLACK&right_color=GREEN&left_text=downloads)](https://pepy.tech/projects/veracross-api3)

A simple way to read and write data in the Veracross API v3 from Python.

- OAuth client-credentials authentication is handled for you
- Pagination is handled automatically for `get` requests
- Rate limiting is tracked, and the library waits for the reset when the limit is nearly used up
- Supports `get`, `post`, and `patch`

## Installation
```bash
pip install veracross_api3
```

Requires Python 3.8+ and `requests`.

## Configuration
```python
import veracross_api3 as v

c = {
    "school": "abcd",
    "client_id": "123456789012345678901234567890",
    "client_secret": "12345678901234567890123456789012345678901234567890",
    "scopes": ["staff_faculty:read",
               "staff_faculty:list",
               "students:read",
               "students:list"]
}

# Create a new object with the library
vc = v.Veracross(c)
```

Request only the scopes your OAuth application has been granted. A missing scope usually shows up as an HTTP 401, and the method returns `None`.

Endpoints and parameters follow the Veracross API documentation: https://api-docs.veracross.com/docs

## Reading data: `get`
```python
vc.get(endpoint, parameters=None, includevaluelists=False)
```

- `endpoint`: the path after `/v3/`, such as `staff_faculty` or `staff_faculty/99999`
- `parameters`: a dictionary of URL query parameters
- `includevaluelists`: when `True`, sends the `X-API-Value-Lists: include` header so value lists come back with the response

Every page is fetched and combined before the method returns. It returns the response's `data` contents: a list for collection endpoints, a dictionary for a single record, or `None` if the request fails.

```python
# Return all faculty and staff
data = vc.get("staff_faculty")

# Return one faculty/staff member by id
data = vc.get("staff_faculty/99999")

# Pass URL parameters in a dictionary
param = {"faculty_type": "12"}
data = vc.get("staff_faculty", parameters=param)

# Include value lists in the response
data = vc.get("staff_faculty", includevaluelists=True)
```

Records are requested 500 per page by default. To use a different page size, set `page_size`:
```python
vc.page_size = 100
```

The older `pull` method name still works, so existing code keeps running:
```python
data = vc.pull("staff_faculty")
```

## Creating records: `post`
```python
vc.post(endpoint, data=None, parameters=None)
```

- `data`: the request body, sent as JSON
- `parameters`: optional URL query parameters

Returns the response JSON as a dictionary. If the server sends an empty body, it returns `{}`. If the request fails, it returns `None`.

```python
new_record = {"data": {"first_name": "Jane", "last_name": "Doe"}}
result = vc.post("some_endpoint", data=new_record)
```

Your configuration needs the matching create scope for the endpoint (see the Veracross docs).

## Updating records: `patch`
```python
vc.patch(endpoint, data=None, parameters=None)
```

- `data`: the fields to update. Veracross requires the record to be wrapped in a `"data"` object. If you pass a dictionary without a `"data"` key, the library wraps it for you.
- `parameters`: optional URL query parameters

Returns the response JSON as a dictionary. If the server sends an empty body, it returns `{}`. If the request fails, it returns `None`.

```python
# These two calls are equivalent
vc.patch("staff_faculty/99999", data={"email_1": "jane.doe@example.com"})
vc.patch("staff_faculty/99999", data={"data": {"email_1": "jane.doe@example.com"}})
```

Your configuration needs the matching update scope for the endpoint (see the Veracross docs).

## Rate limiting
```python
# Requests left in the current rate limit window
vc.rate_limit_remaining

# Seconds until the rate limit resets
vc.rate_limit_reset
```

When fewer than 2 requests remain, the library waits until the limit resets before it continues.

## Debugging
Set `debug` to `True` to print request URLs, headers, status codes, and error response bodies:
```python
vc.debug = True
```

Debug output includes the bearer token, so don't turn it on where logs are shared.

## Version
```python
import veracross_api3
print(veracross_api3.__version__)
```
