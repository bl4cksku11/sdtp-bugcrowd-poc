package client

import (
	"bytes"
	"crypto/x509"
	"encoding/json"
	"encoding/pem"
	"fmt"
	"io/ioutil"
	"mime/multipart"
	"net/textproto"
	"net/url"
)

type Configuration struct {
	MaxFiles uint               `json:"maxFiles" yaml:"maxFiles"`
	Expiration uint             `json:"expiration" yaml:"expiration"`
	Cleanup uint                `json:"cleanup" yaml:"cleanup"`
	AllowUnauthenticated int    `json:"allowUnauthenticated" yaml:"allowUnauthenticated"`
	EnablePublic int            `json:"enablePublic" yaml:"enablePublic"`
	DatabaseType string         `json:"database" yaml:"database"`
}

func (connection Connection) GetConfig() (Configuration, error, int) {
	var config Configuration
	body, err, status := connection.GET(configURL)
	if err != nil {
		return config, err, status
	}

	content, err := ioutil.ReadAll(body)
	if err != nil {
		return config, err, status
	}

	err = json.Unmarshal(content, &config)
	if err != nil {
		return config, err, status
	}

	return config, nil, status
}

func (connection Connection) SetDatabaseType(dbtype string, connstr string) (error, int) {
	if dbtype != "sqlite" && dbtype != "postgres" {
		return fmt.Errorf("Unsupported database type: '%s'", dbtype), -1
	}

	dburl := fmt.Sprintf("%s/database/%s", configURL, dbtype)
	if connstr != "" {
		data := url.Values{}
		data.Add("connectString", connstr)
		dburl += "?" + data.Encode()
	}

	return connection.PUT(dburl, new(bytes.Buffer))
}

func (connection Connection) SetMaxFiles(maxFiles uint) (error, int) {
	url := fmt.Sprintf("%s/maxFiles/%d", configURL, maxFiles)
	return connection.PUT(url, new(bytes.Buffer))
}

func (connection Connection) SetExpiration(exp uint) (error, int) {
	url := fmt.Sprintf("%s/expiration/%d", configURL, exp)
	return connection.PUT(url, new(bytes.Buffer))
}

func (connection Connection) SetCleanupInterval(cleanup uint) (error, int) {
	url := fmt.Sprintf("%s/cleanup/%d", configURL, cleanup)
	return connection.PUT(url, new(bytes.Buffer))
}

func (connection Connection) SetCACertificate(cacert string) (error, int) {
	// Do some basic checks on the certificate before sending it along to the
	// server.
	data, err := ioutil.ReadFile(cacert)
	if err != nil {
		return err, -1
	}

	pemblock, _ := pem.Decode(data)
	if pemblock == nil || pemblock.Type != "CERTIFICATE" {
		return fmt.Errorf("File '%s' does not contain a PEM certificate", cacert), -1
	}

	if x509.IsEncryptedPEMBlock(pemblock) {
		return fmt.Errorf("File '%s' is encrypted and cannot be used", cacert), -1
	}

	_, err = x509.ParseCertificate(pemblock.Bytes)
	if err != nil {
		return err, -1
	}

	// Create the body of the request.
	body := &bytes.Buffer{}
	mpw := multipart.NewWriter(body)

	header := textproto.MIMEHeader{}
	header.Set("Content-Disposition", "form-data; name=\"ca\"; filename=\"ca.pem\"")
	header.Set("Content-Type", "application/x-pem-file")

	part, err := mpw.CreatePart(header)
	if err != nil {
		mpw.Close()
		return err, -1
	}

	part.Write(data)
	mpw.Close()

	return connection.POSTForm(configURL + "/nginx/ca", body, mpw.FormDataContentType())
}

func (connection Connection) SetTLSCertificate(cert string, key string) (error, int) {
	// Do some basic checks on the certificate and key before sending it along
	// to the server.
	certdata, err := ioutil.ReadFile(cert)
	if err != nil {
		return err, -1
	}

	pemblock, _ := pem.Decode(certdata)
	if pemblock == nil || pemblock.Type != "CERTIFICATE" {
		return fmt.Errorf("File '%s' does not contain a PEM certificate", cert), -1
	}

	if x509.IsEncryptedPEMBlock(pemblock) {
		return fmt.Errorf("File '%s' is encrypted and cannot be used", cert), -1
	}

	_, err = x509.ParseCertificate(pemblock.Bytes)
	if err != nil {
		return err, -1
	}

	keydata, err := ioutil.ReadFile(key)
	if err != nil {
		return err, -1
	}

	pemblock, _ = pem.Decode(keydata)
	if pemblock == nil || pemblock.Type != "RSA PRIVATE KEY" {
		return fmt.Errorf("File '%s' does not contain a PEM private key", key), -1
	}

	if x509.IsEncryptedPEMBlock(pemblock) {
		return fmt.Errorf("File '%s' is encrypted and cannot be used", key), -1
	}

	_, err = x509.ParsePKCS1PrivateKey(pemblock.Bytes)
	if err != nil {
		return err, -1
	}

	// Create the body of the request.
	body := &bytes.Buffer{}
	mpw := multipart.NewWriter(body)

	header := textproto.MIMEHeader{}
	header.Set("Content-Disposition", "form-data; name=\"cert\"; filename=\"cert.pem\"")
	header.Set("Content-Type", "application/x-pem-file")

	part, err := mpw.CreatePart(header)
	if err != nil {
		mpw.Close()
		return err, -1
	}

	part.Write(certdata)

	header = textproto.MIMEHeader{}
	header.Set("Content-Disposition", "form-data; name=\"key\"; filename=\"key.pem\"")
	header.Set("Content-Type", "application/x-pem-file")

	part, err = mpw.CreatePart(header)
	if err != nil {
		mpw.Close()
		return err, -1
	}

	part.Write(keydata)
	mpw.Close()

	return connection.POSTForm(configURL + "/nginx/tls", body, mpw.FormDataContentType())
}
