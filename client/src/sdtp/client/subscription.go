package client

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io/ioutil"
	"net/url"
)

type Subscription struct {
	SID  string                     `yaml:"sid,omitempty"`
	Tags map[string]interface{}     `yaml:"tags,omitempty,inline"`
}

func (connection Connection) GetSubscriptions(username string) ([]Subscription, error) {
	var list []Subscription
	data := url.Values{}
	data.Add("username", username)

	body, err, _ := connection.GET(subscriptionURL + "?" + data.Encode())
	if err != nil {
		return list, err
	}

	content, err := ioutil.ReadAll(body)
	if err != nil {
		return list, err
	}

	var obj map[string]interface{}

	err = json.Unmarshal(content, &obj)
	if err != nil {
		return list, err
	}

	for key, value := range obj {
		ns := Subscription { SID: key, Tags: value.(map[string]interface{}) }
		list = append(list, ns)
	}

	return list, nil
}

func (connection Connection) PutSubscription(username string, tags map[string]interface{}) (error, int) {
	data := url.Values{}
	data.Add("username", username)

	for key, value := range tags {
		if key == "username" {
			return fmt.Errorf("Invalid tag %s=%s", key, value), -1
		}

		data.Add(key, value.(string))
	}

	return connection.PUT(subscriptionURL + "?" + data.Encode(), new(bytes.Buffer))
}

func (connection Connection) DeleteSubscription(sid string) (error, int) {
	return connection.DELETE(subscriptionURL + "/" + sid)
}
