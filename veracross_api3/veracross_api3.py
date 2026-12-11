import requests
import time
import datetime
from urllib import parse


class Veracross:
    def __init__(self, config):
        self.bearer_token = None
        self.school = config["school"]
        self.token_url = f"https://accounts.veracross.com/{self.school}/oauth/token"
        self.api_base_url = f"https://api.veracross.com/{self.school}/v3/"
        self.client_id = config["client_id"]
        self.client_secret = config["client_secret"]
        self.scopes = config["scopes"]

        # Default page size
        self.page_size = 500

        # Requests Session
        self.session = requests.Session()

        # Session Headers
        # X-Page-Size is sent per request in get_header so changes to
        # page_size after construction take effect.
        self.session.headers.update({'Accept': 'application/json'})

        # OAuth Token Expired
        self.token_expire_time = datetime.datetime.now() - datetime.timedelta(days=1)

        # Rate limit defaults
        self.rate_limit_remaining = 300
        self.rate_limit_reset = 0

        # DEBUG Logs
        # When set, dump a bunch of info
        self.debug = False

    def __repr__(self):
        if self.bearer_token:
            return f"Veracross_API3 connected to {self.api_base_url}"
        else:
            return "Veracross_API3"

    def debug_log(self, text):
        """
        If debug enabled - print stuff
        :param text:
        :return:
        """
        if self.debug:
            print(text)

    def get_authorization_token(self):
        """
        Get / refresh bearer token from veracross api.
        :return: string: bearer token
        """
        s = requests.Session()

        headers = {'Accept': 'application/json',
                   'Content-Type': 'application/x-www-form-urlencoded'}

        try:
            payload = {
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'grant_type': 'client_credentials',
                'scope': ' '.join(self.scopes)
            }
            r = s.post(self.token_url, data=payload, headers=headers)
            json = r.json()

            self.bearer_token = json["access_token"]
            self.session.headers.update({'Authorization': 'Bearer ' + self.bearer_token})

            self.debug_log(f"Bearer token: {self.bearer_token[:5]}...{self.bearer_token[-5:]}")

            return json["access_token"]
        except Exception as e:
            print(e)

    def get_header(self,
                   includevaluelists=False,
                   page=None):
        """
        Build per-request headers based on additional options requested.
        :param includevaluelists: include value lists in the response
        :param page: page number for pagination
        :return: dict of headers, always including X-Page-Size
        """
        headers = {"X-Page-Size": str(self.page_size)}
        if includevaluelists:
            headers["X-API-Value-Lists"] = "include"
        if page:
            headers["X-Page-Number"] = str(page)
        return headers

    def check_rate_limit(self, headers):
        if "X-Rate-Limit-Remaining" in headers:
            self.rate_limit_remaining = int(headers["X-Rate-Limit-Remaining"])

            now = int(time.time())
            reset = int(headers["X-Rate-Limit-Reset"])
            wait = reset - now
            self.rate_limit_reset = int(wait)

            if int(headers["X-Rate-Limit-Remaining"]) < 2:
                self.debug_log("VC rate limit reached. Waiting {} seconds.".format(wait))
                time.sleep(wait)

            self.debug_log(f"X-Rate-Limit-Remaining Header: {headers['X-Rate-Limit-Remaining']}")
            self.debug_log(f"X-Rate-Limit-Reset Header: {headers['X-Rate-Limit-Reset']}")
            self.debug_log(f"This rate limit value: {self.rate_limit_remaining}")

        else:
            return False

    def get(self, endpoint, parameters=None, includevaluelists=False):
        """
        Get requested data from veracross api.
        :return: data
        """
        self.get_authorization_token()

        if parameters:
            url = self.api_base_url + endpoint + "?" + parse.urlencode(parameters, safe=':-')
        else:
            url = self.api_base_url + endpoint

        self.debug_log(f"V-Get URL: {url}")

        # Why are we doing it this way?
        # First page then other pages?
        # If one record is returned a dictionary is returned.
        # If multiple records are returned it is returning a list.

        # Get first page
        page = 1
        r = self.session.get(url, headers=self.get_header(includevaluelists=includevaluelists))

        self.debug_log(f"V-Get HTTP Headers: {r.headers}")
        self.debug_log(f"V-Get HTTP Status Code: {r.status_code}")

        if r.status_code == 401:
            # Possible a scope is missing
            self.debug_log(f"V-Get 401: Missing Scope?")
            self.debug_log(r.text)
            return None

        if r.status_code == 200:
            self.check_rate_limit(headers=r.headers)
            data = r.json()
            data = data['data']
            last_count = len(data)
            self.debug_log("V-Get data length page 1: {}".format(len(data)))
        else:
            return None

        # Any other pages to get?
        while last_count >= self.page_size:
            page += 1
            r = self.session.get(url,
                                 headers=self.get_header(includevaluelists=includevaluelists,
                                                         page=page)
                                 )

            self.debug_log("V-Get Page Number: {}".format(page))
            self.debug_log(f"V-Get HTTP Headers: {r.headers}")
            self.debug_log(f"V-Get HTTP Status Code: {r.status_code}")

            # Handle 401
            if r.status_code == 401:
                # Possible a scope is missing
                self.debug_log(f"V-Get 401: Missing Scope?")
                self.debug_log(r.text)
                return None

            if r.status_code == 200:
                self.check_rate_limit(headers=r.headers)
                next_page = r.json()
                last_count = len(next_page['data'])
                data = data + next_page['data']

                self.debug_log("V-Get data length: {}".format(len(data)))

        return data

    # Backwards compatibility for callers using the former method name.
    pull = get

    def post(self, endpoint, data=None, parameters=None):
        """
        Post data to a Veracross API endpoint.

        :param endpoint: API endpoint path relative to the v3 base URL
        :param data: request body to send as JSON
        :param parameters: optional URL query parameters
        :return: response JSON as a Python dictionary, or None on failure
        """
        self.get_authorization_token()

        url = self.api_base_url + endpoint
        self.debug_log(f"V-Post URL: {url}")

        r = self.session.post(url, params=parameters, json=data)

        self.debug_log(f"V-Post HTTP Headers: {r.headers}")
        self.debug_log(f"V-Post HTTP Status Code: {r.status_code}")

        if r.status_code == 401:
            self.debug_log("V-Post 401: Missing Scope?")
            self.debug_log(r.text)
            return None

        if not r.ok:
            self.debug_log(r.text)
            return None

        self.check_rate_limit(headers=r.headers)

        if not r.content:
            return {}

        return r.json()

    def patch(self, endpoint, data=None, parameters=None):
        """
        Patch (update) a record at a Veracross API endpoint.

        :param endpoint: API endpoint path relative to the v3 base URL
        :param data: record fields to update; wrapped as {"data": ...} if not already
        :param parameters: optional URL query parameters
        :return: response JSON as a Python dictionary, or None on failure
        """
        self.get_authorization_token()

        # Veracross requires the record to be wrapped in a "data" object
        if data is not None and not (isinstance(data, dict) and "data" in data):
            data = {"data": data}

        url = self.api_base_url + endpoint
        self.debug_log(f"V-Patch URL: {url}")

        self.debug_log(f"V-Patch Data: {data}")

        r = self.session.patch(url, params=parameters, json=data)

        self.debug_log(f"V-Patch HTTP Headers: {r.headers}")
        self.debug_log(f"V-Patch HTTP Status Code: {r.status_code}")

        if r.status_code == 401:
            self.debug_log("V-Patch 401: Missing Scope?")
            self.debug_log(r.text)
            return None

        if not r.ok:
            self.debug_log(r.text)
            return None

        self.check_rate_limit(headers=r.headers)

        if not r.content:
            return {}

        return r.json()
