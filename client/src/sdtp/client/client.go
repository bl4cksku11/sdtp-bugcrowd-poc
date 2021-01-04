package client

import (
	"crypto/tls"
	"crypto/x509"
	"fmt"
	"io"
	"io/ioutil"
	"net/http"
)

const (
	accountURL string = "sdtp/v1/accounts"
	configURL string = "sdtp/v1/config"
	fileURL string = "sdtp/v1/files"
	subscriptionURL string = "sdtp/v1/subscriptions"
)

type Connection struct {
	transport *http.Transport
	base      string
}

func Connect(cacert_file string,
	cert_file string,
	key_file string,
	base string) (Connection, error) {

	var connection Connection

	if cert_file == "" || key_file == "" {
		return Connection{
			transport: &http.Transport{},
			base:      base}, nil
	}

	cert, err := tls.LoadX509KeyPair(cert_file, key_file)
	if err != nil {
		return connection,
			fmt.Errorf("Certificate Error (%s %s): %s",
				cert_file, key_file, err)
	}

	certpool, _ := x509.SystemCertPool()
	if certpool == nil {
		certpool = x509.NewCertPool()
	}

	if cacert_file != "" {
		cacert, err := ioutil.ReadFile(cacert_file)
		if err != nil {
			return connection,
				fmt.Errorf("CA Certificate Error (%s) : %s",
					cacert_file, err)
		}

		certpool.AppendCertsFromPEM(cacert)
	}

	tlsConfig := &tls.Config{
		Certificates: []tls.Certificate{cert},
		RootCAs:      certpool,
	}

	tlsConfig.BuildNameToCertificate()

	return Connection{
		transport: &http.Transport{TLSClientConfig: tlsConfig},
		base:      base}, nil
}

func sdtp_error(resp *http.Response) error {
	return fmt.Errorf("%s : %s", resp.Header.Get("SDTP-TransactionID"),
		resp.Status)
}

//----------------------------------------------------------------------
// GET a path, and body
//----------------------------------------------------------------------
func (connection Connection) GET(path string) (io.ReadCloser, error, int) {
	var reader io.ReadCloser

	client := http.Client{Transport: connection.transport}

	resp, err := client.Get(connection.base + path)
	if err != nil {
		return reader, err, -1
	}

	if resp.StatusCode != 200 {
		resp.Body.Close()
		return reader, sdtp_error(resp), resp.StatusCode
	}

	return resp.Body, nil, resp.StatusCode
}

//----------------------------------------------------------------------
// DELETE a path
//----------------------------------------------------------------------
func (connection Connection) DELETE(path string) (error, int) {
	client := http.Client{Transport: connection.transport}

	req, err := http.NewRequest("DELETE", connection.base+path, nil)
	if err != nil {
		return err, -1
	}

	resp, err := client.Do(req)
	if err != nil {
		return err, -1
	}

	if resp.StatusCode != 204 {
		return sdtp_error(resp), resp.StatusCode
	}

	return nil, resp.StatusCode
}

//----------------------------------------------------------------------
// PUT content to a path
//----------------------------------------------------------------------
func (connection Connection) PUT(path string, content io.Reader) (error, int) {
	req, err := http.NewRequest("PUT", connection.base+path, content)
	if err != nil {
		return err, -1
	}

	client := http.Client{Transport: connection.transport}
	resp, err := client.Do(req)
	if err != nil {
		return err, -1
	}

	resp.Body.Close()

	if resp.StatusCode != 204 {
		return sdtp_error(resp), resp.StatusCode
	}

	return nil, resp.StatusCode
}

//----------------------------------------------------------------------
// POST content to a path
//----------------------------------------------------------------------
func (connection Connection) POSTForm(path string, content io.Reader, contentType string) (error, int) {
	req, err := http.NewRequest("POST", connection.base+path, content)
	if err != nil {
		return err, -1
	}

	req.Header.Add("Content-Type", contentType)

	client := http.Client{Transport: connection.transport}
	resp, err := client.Do(req)
	if err != nil {
		return err, -1
	}

	resp.Body.Close()

	if resp.StatusCode != 204 {
		return sdtp_error(resp), resp.StatusCode
	}

	return nil, resp.StatusCode
}
