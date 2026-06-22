'''html parser website structure written in with html structure was scrapp with this code 
    not yet cleaned https://www.classicflowcontrols.com/contact-us.html
    '''
# https://www.teamwater.in/     <----- try with this web

import requests
from bs4 import BeautifulSoup
import re

# ------------   fetch the data -----------------
def fetch_page(url):                                    
    headers = {"user-agent": "Mozilla/5.0"}
    res = requests.get(url, headers=headers)
    html = res.text
    # print(html)
    return html
# ------------ Parse data ---------
def parse_data(html):
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text()
    return text, soup

# ------------ phone Number extract ---------
def contact_data(text):
    phone = re.findall(r'\+?[\d\s\-\(\)]{7,20}', text)
    phones = [p.strip() for p in phone if len(re.sub(r'\D', '', p)) >= 7]
    
    return phones
# ------------  Email data extract ------------
def email_data(soup):
    # emails = re.findall(r'[\w.\-]+@[\w.\-]+\.\w+', text)
    email_links = [a['href'].replace('mailto:', '') 
               for a in soup.find_all('a', href=True) 
               if 'mailto:' in a['href']]
    return email_links

# --------- save as csv ---- not ready -----------
def save_csv(phones, email_links):
    pass

def main():
    url = input("Enter the Url: ")
    html = fetch_page(url)
    text, soup = parse_data(html)   # unpack both values at once
    phones = contact_data(text)
    email = email_data(soup)
    print(phones)
    print(email)



if __name__ == "__main__":
    main()


