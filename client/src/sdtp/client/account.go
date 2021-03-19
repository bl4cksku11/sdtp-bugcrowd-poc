package client

import (
	"bytes"
	"encoding/json"
	"io/ioutil"
	"net/url"
)

type Account struct {
	Username     string              `json:"username,omitempty"`
	Role         string              `json:"role"`
	Subscription []Subscription      `json:"subscription,omitempty" yaml:"subscription,omitempty"`
}

func accturl(username string, role string) string {
	args := url.Values{}
	args.Add("username", username)

	if role != "" {
		args.Add("role", role)
	}

	return accountURL + "?" + args.Encode()
}

//----------------------------------------------------------------------
// Put an account
//----------------------------------------------------------------------
func (connection Connection) PutAccount(acct Account) (error, int) {
	return connection.PUT(accturl(acct.Username, acct.Role), new(bytes.Buffer))
}

//----------------------------------------------------------------------
// Delete account for a specified username
//----------------------------------------------------------------------
func (connection Connection) DeleteAccount(username string) (error, int) {
	return connection.DELETE(accturl(username, ""))
}

//----------------------------------------------------------------------
// Get list of all accounts
//----------------------------------------------------------------------
func (connection Connection) ListAccounts() ([]Account, error) {
	var acctlist []Account

	body, err, _ := connection.GET(accountURL)
	if err != nil {
		return acctlist, err
	}

	content, err := ioutil.ReadAll(body)
	if err != nil {
		return acctlist, err
	}

	err = json.Unmarshal(content, &acctlist)
	if err != nil {
		return acctlist, err
	}

	return acctlist, nil
}
