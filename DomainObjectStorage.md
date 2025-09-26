Setting up hosting
Written by

Yandex Cloud
Improved by

Tania L.
Updated at July 14, 2025
You can host your static website in Object Storage. A static website is based on such client-side technologies as HTML, CSS, or JavaScript. It may not contain any scripts that run on the web server side.

In a static website, pages are objects in a bucket, where object keys match the website page paths, and the full URL of a page has http(s)://website.yandexcloud.net/<bucket_name>/<object_key> format.

Object Storage buckets support:

Static website hosting.
Redirects for all requests.
Conditional request redirects.
Static website hosting





If you do not have the Yandex Cloud CLI installed yet, install and initialize it.

By default, the CLI uses the folder specified when creating the profile. To change the default folder, use the yc config set folder-id <folder_ID> command. You can also set a different folder for any specific command using the --folder-name or --folder-id parameter.

See the description of the CLI command for setting up static website hosting in a bucket:

yc storage bucket update --help

Create a hosting configuration file in JSON format. Here is an example:

{
  "index": "index.html",
  "error": "error404.html"
}

Where:

index: Absolute path to the website home page file.

Warning

The key of the object containing your website homepage must not include the / character.

error: Absolute path to the file the user will see in case of 4xx errors.

Run this command:

yc storage bucket update --name <bucket_name> \
  --website-settings-from-file <path_to_file>

Where:

--name: Bucket name.
--website-settings-from-file: Path to the hosting configuration file.
Result:

name: my-bucket
folder_id: b1gjs8dck8bv********
default_storage_class: STANDARD
versioning: VERSIONING_SUSPENDED
max_size: "10737418240"
acl: {}
created_at: "2022-12-14T08:42:16.273717Z"

To make sure the bucket description now contains the hosting settings, run this command:

yc storage --name <bucket_name> bucket get --full

Result:

website_settings:
  index: index.html
  error: error404.html
  redirect_all_requests: {}




















Redirects for all requests
If you do not have the Yandex Cloud CLI installed yet, install and initialize it.

By default, the CLI uses the folder specified when creating the profile. To change the default folder, use the yc config set folder-id <folder_ID> command. You can also set a different folder for any specific command using the --folder-name or --folder-id parameter.

See the description of the CLI command for setting up redirects for all requests:

yc storage bucket update --help

Create a redirect configuration file in JSON format. For example:

{
  "redirectAllRequests": {
    "protocol": "PROTOCOL_HTTP",
    "hostname": "example.com"
  }
}

Where:

protocol: Data transfer protocol, PROTOCOL_HTTP or PROTOCOL_HTTPS. By default, the original request protocol is used.
hostname: Domain name of the host to act as the redirect target for all requests to the current bucket.
Run this command:

yc storage bucket update --name <bucket_name> \
  --website-settings-from-file <path_to_file>

Where:

--name: Bucket name.
--website-settings-from-file: Path to the redirect configuration file.
Result:

name: my-bucket
folder_id: b1gjs8dck8bv********
default_storage_class: STANDARD
versioning: VERSIONING_SUSPENDED
max_size: "10737418240"
acl: {}
created_at: "2022-12-14T08:42:16.273717Z"
























Request redirects from HTTP to HTTPS are enabled automatically once you set up HTTPS access to a bucket. No other settings are required.

Conditional request redirects
With routing rules, you can redirect requests based on the object name prefixes or HTTP response codes. This enables you to redirect object requests to different web pages (if the object was removed) or redirect the requests that return errors.

If you do not have the Yandex Cloud CLI installed yet, install and initialize it.

By default, the CLI uses the folder specified when creating the profile. To change the default folder, use the yc config set folder-id <folder_ID> command. You can also set a different folder for any specific command using the --folder-name or --folder-id parameter.

See the description of the CLI command for setting up conditional request redirects:

yc storage bucket update --help

Create a conditional redirect configuration file in JSON format. Here is an example:

{
  "index": "index.html",
  "error": "error404.html",
  "routingRules": [
    {
      "condition": {
        "httpErrorCodeReturnedEquals": "404",
        "keyPrefixEquals": "key"
      },
      "redirect": {
        "hostname": "example.com",
        "httpRedirectCode": "301",
        "protocol": "PROTOCOL_HTTP",
        "replaceKeyPrefixWith": "prefix",
        "replaceKeyWith": "key"
      } 
    }
  ]
}

Where:

index: Absolute path to the website home page file. This is a required parameter.

Note

You need to provide the absolute path to the homepage file with conditional redirection settings, even if this parameter is already set for the bucket.

error: Absolute path to the file the user will see in case of 4xx errors. This is an optional parameter.

condition: Condition to trigger a redirect:

httpErrorCodeReturnedEquals: HTTP response code.
keyPrefixEquals: Object key prefix.
redirect: Redirect settings:

hostname: Domain name of the host to act as the redirect target for all requests to the current bucket.
httpRedirectCode: New HTTP response code.
protocol: New data transfer protocol, PROTOCOL_HTTP or PROTOCOL_HTTPS. By default, the original request protocol is used.
replaceKeyPrefixWith: New object key prefix.
replaceKeyWith: New object key.
Run this command:

yc storage bucket update --name <bucket_name> \
  --website-settings-from-file <path_to_file>

Where:

--name: Bucket name.
--website-settings-from-file: Path to the conditional redirect configuration file.
Result:

name: my-bucket
folder_id: b1gjs8dck8bv********
default_storage_class: STANDARD
versioning: VERSIONING_SUSPENDED
max_size: "10737418240"
acl: {}
created_at: "2022-12-14T08:42:16.273717Z"

Request redirects from HTTP to HTTPS are enabled automatically once you set up HTTPS access to a bucket. No other settings are required.

See also
Custom domain
Multiple domain name support for a website
Configuring HTTPS


Custom domain
Written by

Yandex Cloud
Improved by

Tania L.
Updated at August 20, 2025
You can use a custom domain, e.g., example.com, to publish your website.

To use a custom domain:

Create a bucket. Name it the same as your domain, e.g., example.com.

Configure the bucket as hosting.

On the DNS server, create a public DNS zone and a resource record to link your domain name to the bucket.

This option is available for buckets with a dot in their name, e.g., example.com.
















Here is an example of DNS zone parameters:

Zone: example.com.
Type: Public
An example of a CNAME resource record looks like this:

example.com CNAME example.com.website.yandexcloud.net

To use a CNAME resource record, make sure your domain name belongs to at least a third-level domain. This restriction is due to the way CNAME records are handled on DNS hosting platforms. For more information, see RFC 1912, section 2.4.

Updating resource records may take a while.

To make your website available over HTTPS:

(Optional) Add your own certificate to Certificate Manager or issue a free-of-charge Let's Encrypt certificate.

Note

Certificate Manager usage is free of charge; for more information, see Yandex Certificate Manager pricing policy.

Configure HTTPS by linking a Certificate Manager certificate to your bucket or uploading your own.

Request redirects from HTTP to HTTPS are enabled automatically once you set up HTTPS access to a bucket. No other settings are required.

Alert

Starting August 1, 2025, Object Storage no longer supports the TLS protocol versions 1.0 and 1.1.

For more information, see TLS protocol.

Once you successfully complete all the steps, you will have access to objects via links in <domain_name>/<object_key> format.


Custom domain
Written by

Yandex Cloud
Improved by

Tania L.
Updated at August 20, 2025
You can use a custom domain, e.g., example.com, to publish your website.

To use a custom domain:

Create a bucket. Name it the same as your domain, e.g., example.com.

Configure the bucket as hosting.

On the DNS server, create a public DNS zone and a resource record to link your domain name to the bucket.

This option is available for buckets with a dot in their name, e.g., example.com.

Warning

Cloud DNS usage is chargeable; for more information, see Cloud DNS pricing policy.

In the management console, select Object Storage from the list of services and go to the bucket you want to use your custom domain for.

In the left-hand panel, select  Settings and go to the Website tab.

In Hosting, under Domains in Cloud DNS, click Create record.

Note

Under Domains in Cloud DNS in the Hosting section, you can only see those domains that were created directly through this interface. Records created in Cloud DNS will not be shown.

In the window that opens, click Create zone and select the domain zone that matches the bucket name, e.g., example.com.. Click Create.

Expand Additional settings.

In the TTL (in seconds) field, specify the resource record time to live or select a value from the list.

Click Create.

Click Save.

To gain access to public zone domain names, delegate the domain by specifying the ns1.yandexcloud.net and ns2.yandexcloud.net server addresses in your domain registrar account.

Delegating a domain and updating resource records may take a while.

You can also use Cloud DNSto create a DNS zone and resource record.





To make your website available over HTTPS:

(Optional) Add your own certificate to Certificate Manager or issue a free-of-charge Let's Encrypt certificate.

Note

Certificate Manager usage is free of charge; for more information, see Yandex Certificate Manager pricing policy.

Configure HTTPS by linking a Certificate Manager certificate to your bucket or uploading your own.

Request redirects from HTTP to HTTPS are enabled automatically once you set up HTTPS access to a bucket. No other settings are required.

Alert

Starting August 1, 2025, Object Storage no longer supports the TLS protocol versions 1.0 and 1.1.

For more information, see TLS protocol.

Once you successfully complete all the steps, you will have access to objects via links in <domain_name>/<object_key> format.



Configuring HTTPS
Written by

Yandex Cloud
Improved by

Tania L.
Updated at August 20, 2025
If you are using your bucket to host a static website, you need to upload your own security certificate and the respective secret key to access the website over HTTPS.

Alert

Starting August 1, 2025, Object Storage no longer supports the TLS protocol versions 1.0 and 1.1.

For more information, see TLS protocol.

Object Storage only supports PEM-encoded certificates.

Note

The bucket becomes accessible over HTTPS within 30 minutes of uploading the certificate.

Request redirects from HTTP to HTTPS are enabled automatically once you set up HTTPS access to a bucket. No other settings are required.

Selecting a certificate from Certificate Manager









If you do not have the Yandex Cloud CLI installed yet, install and initialize it.

By default, the CLI uses the folder specified when creating the profile. To change the default folder, use the yc config set folder-id <folder_ID> command. You can also set a different folder for any specific command using the --folder-name or --folder-id parameter.

See the description of the CLI command for editing a bucket ACL:

yc storage bucket update --help

Run this command:

yc storage bucket set-https --name <bucket_name> --certificate-id <certificate_ID> 

Where:

--name: Name of the bucket to configure HTTPS for.
--certificate-id: Certificate ID in Certificate Manager.
Result:

source_type: SOURCE_TYPE_MANAGED_BY_CERTIFICATE_MANAGER
certificate_id: fpqe2g0hfr0e********

Uploading a custom security certificate
To upload a custom certificate, use Certificate Manager.

When uploading a certificate chain, make sure it starts with the domain certificate and ends with the root one. To create a chain file, use the following command:

cat domain.pem intermediate.pem rootca.pem > bundle.pem

Where domain.pem is the domain certificate, intermediate.pem is the intermediate certificate, rootca.pem is the root certificate, and bundle.pem is the resulting chain.

To upload a certificate:

In the management console, select Object Storage from the list of services and go to the bucket in question.
In the left-hand panel, select  Security.
Select the HTTPS tab.
Click Configure.
In the Source field, select Your certificate.
Add Certificate and Secret key.
Click Save.

Privacy-Enhanced Mail

Article
Talk
Read
Edit
View history

Tools
Appearance hide
Text

Small

Standard

Large
Width

Standard

Wide
Color (beta)

Automatic

Light

Dark
From Wikipedia, the free encyclopedia
Internet security
protocols
Key management
KerberosRPKIPKIXWeb of trustX.509XKMS
Application layer
DKIMDMARCHTTPSPGPSender IDSPFS/MIMESSHTLS/SSL
Domain Name System
DANEDNSSECDNS over HTTPSDNS over TLSCAA
Internet Layer
IKEIPsecL2TPOpenVPNPPTPWireGuard
vte
Privacy-Enhanced Mail (PEM) is a de facto file format for storing and sending cryptographic keys, certificates, and other data, based on a set of 1993 IETF standards defining "privacy-enhanced mail." While the original standards were never broadly adopted and were supplanted by PGP and S/MIME, the textual encoding they defined became very popular. The PEM format was eventually formalized by the IETF in RFC 7468.[1]

Format
Many cryptography standards use ASN.1 to define their data structures, and Distinguished Encoding Rules (DER) to serialize those structures.[2] Because DER produces binary output, it can be challenging to transmit the resulting files through systems, like electronic mail, that only support ASCII.

The PEM format solves this problem by encoding the binary data using base64. PEM also defines a one-line header, consisting of -----BEGIN, a label, and -----, and a one-line footer, consisting of -----END, a label, and -----. The label determines the type of message encoded. Common labels include CERTIFICATE, CERTIFICATE REQUEST, PRIVATE KEY and X509 CRL.

-----BEGIN PRIVATE KEY-----

-----END PRIVATE KEY-----
PEM data is commonly stored in files with a ".pem" suffix, a ".cer" or ".crt" suffix (for certificates), or a ".key" suffix (for public or private keys).[3] The label inside a PEM file represents the type of the data more accurately than the file suffix, since many different types of data can be saved in a ".pem" file. In particular PEM refers to the header and base64 wrapper for a binary format contained within, but does not specify any type or format for the binary data, so that a PEM file may contain "almost anything base64 encoded and wrapped with BEGIN and END lines".[4]

Examples
An operating system might provide a PEM file containing a list of trusted CA certificates, each of which in its own BEGIN/END sections;
A web server might be configured with a "chain" file containing an end-entity certificate plus a list of intermediate certificates, each of which in its own BEGIN/END sections.
Privacy-enhanced mail
The PEM format was first developed in the privacy-enhanced mail series of RFCs: RFC 1421, RFC 1422, RFC 1423, and RFC 1424. These standards assumed prior deployment of a hierarchical public key infrastructure (PKI) with a single root. Such a PKI was never deployed, due to operational cost and legal liability concerns.[citation needed] These standards were eventually obsoleted by PGP and S/MIME, competing e-mail encryption standards.[citation needed]


Object Storage API, REST: Bucket.SetHTTPSConfig
Written by

Yandex Cloud
Updated at August 8, 2025
Updates the HTTPS configuration for the specified bucket.

The updated configuration could take up to 30 minutes to apply to the bucket.

HTTP request
POST https://storage.api.cloud.yandex.net/storage/v1/buckets/{name}:setHttpsConfig

Path parameters
Field

Description

name

string

Required field. Name of the bucket to update the HTTPS configuration for.

Body parameters
{
  // Includes only one of the fields `selfManaged`, `certificateManager`
  "selfManaged": {
    "certificatePem": "string",
    "privateKeyPem": "string"
  },
  "certificateManager": {
    "certificateId": "string"
  }
  // end of the list of possible fields
}

Field

Description

selfManaged

SelfManagedHTTPSConfigParams

Your TLS certificate, uploaded directly.

Object Storage only supports PEM-encoded certificates.

Includes only one of the fields selfManaged, certificateManager.

HTTPS configuration parameters.

certificateManager

CertificateManagerHTTPSConfigParams

TLS certificate from Certificate Manager.

To create a certificate in Certificate Manager, make a
yandex.cloud.certificatemanager.v1.CertificateService.Create request.

Includes only one of the fields selfManaged, certificateManager.

HTTPS configuration parameters.

SelfManagedHTTPSConfigParams
Field

Description

certificatePem

string

PEM-encoded certificate.

privateKeyPem

string

PEM-encoded private key for the certificate.

CertificateManagerHTTPSConfigParams
A resource for a TLS certificate from Certificate Manager.

Field

Description

certificateId

string

ID of the certificate.

To get the list of all available certificates, make a yandex.cloud.certificatemanager.v1.CertificateService.List
request.

Response
HTTP Code: 200 - OK

{
  "id": "string",
  "description": "string",
  "createdAt": "string",
  "createdBy": "string",
  "modifiedAt": "string",
  "done": "boolean",
  "metadata": {
    "name": "string"
  },
  // Includes only one of the fields `error`, `response`
  "error": {
    "code": "integer",
    "message": "string",
    "details": [
      "object"
    ]
  },
  "response": {
    "name": "string",
    "sourceType": "string",
    "issuer": "string",
    "subject": "string",
    "dnsNames": [
      "string"
    ],
    "notBefore": "string",
    "notAfter": "string",
    "certificateId": "string"
  }
  // end of the list of possible fields
}

An Operation resource. For more information, see Operation.

Field

Description

id

string

ID of the operation.

description

string

Description of the operation. 0-256 characters long.

createdAt

string (date-time)

Creation timestamp.

String in RFC3339 text format. The range of possible values is from
0001-01-01T00:00:00Z to 9999-12-31T23:59:59.999999999Z, i.e. from 0 to 9 digits for fractions of a second.

To work with values in this field, use the APIs described in the
Protocol Buffers reference.
In some languages, built-in datetime utilities do not support nanosecond precision (9 digits).

createdBy

string

ID of the user or service account who initiated the operation.

modifiedAt

string (date-time)

The time when the Operation resource was last modified.

String in RFC3339 text format. The range of possible values is from
0001-01-01T00:00:00Z to 9999-12-31T23:59:59.999999999Z, i.e. from 0 to 9 digits for fractions of a second.

To work with values in this field, use the APIs described in the
Protocol Buffers reference.
In some languages, built-in datetime utilities do not support nanosecond precision (9 digits).

done

boolean

If the value is false, it means the operation is still in progress.
If true, the operation is completed, and either error or response is available.

metadata

SetBucketHTTPSConfigMetadata

Service-specific metadata associated with the operation.
It typically contains the ID of the target resource that the operation is performed on.
Any method that returns a long-running operation should document the metadata type, if any.

error

Status

The error result of the operation in case of failure or cancellation.

Includes only one of the fields error, response.

The operation result.
If done == false and there was no failure detected, neither error nor response is set.
If done == false and there was a failure detected, error is set.
If done == true, exactly one of error or response is set.

response

HTTPSConfig

The normal response of the operation in case of success.
If the original method returns no data on success, such as Delete,
the response is google.protobuf.Empty.
If the original method is the standard Create/Update,
the response should be the target resource of the operation.
Any method that returns a long-running operation should document the response type, if any.

Includes only one of the fields error, response.

The operation result.
If done == false and there was no failure detected, neither error nor response is set.
If done == false and there was a failure detected, error is set.
If done == true, exactly one of error or response is set.

SetBucketHTTPSConfigMetadata
Field

Description

name

string

Name of the bucket the HTTPS configuration is being updated for.

Status
The error result of the operation in case of failure or cancellation.

Field

Description

code

integer (int32)

Error code. An enum value of google.rpc.Code.

message

string

An error message.

details[]

object

A list of messages that carry the error details.

HTTPSConfig
A resource for HTTPS configuration of a bucket.

Field

Description

name

string

Name of the bucket.

sourceType

enum (SourceType)

Type of TLS certificate source.

SOURCE_TYPE_UNSPECIFIED
SOURCE_TYPE_SELF_MANAGED: Your certificate, uploaded directly.
SOURCE_TYPE_MANAGED_BY_CERTIFICATE_MANAGER: Certificate managed by Certificate Manager.
issuer

string

Issuer of the TLS certificate.

subject

string

Subject of the TLS certificate.

dnsNames[]

string

List of DNS names of the TLS certificate (Subject Alternative Name field).

notBefore

string (date-time)

Start of the TLS certificate validity period (Not Before field).

String in RFC3339 text format. The range of possible values is from
0001-01-01T00:00:00Z to 9999-12-31T23:59:59.999999999Z, i.e. from 0 to 9 digits for fractions of a second.

To work with values in this field, use the APIs described in the
Protocol Buffers reference.
In some languages, built-in datetime utilities do not support nanosecond precision (9 digits).

notAfter

string (date-time)

End of the TLS certificate validity period (Not After field)

String in RFC3339 text format. The range of possible values is from
0001-01-01T00:00:00Z to 9999-12-31T23:59:59.999999999Z, i.e. from 0 to 9 digits for fractions of a second.

To work with values in this field, use the APIs described in the
Protocol Buffers reference.
In some languages, built-in datetime utilities do not support nanosecond precision (9 digits).

certificateId

string

ID of the TLS certificate in Certificate Manager.

To get information about the certificate from Certificate Manager, make a
yandex.cloud.certificatemanager.v1.CertificateService.Get request.


Object Storage API, REST: Bucket.GetHTTPSConfig
Written by

Yandex Cloud
Updated at August 8, 2025
Returns the HTTPS configuration for the specified bucket.

HTTP request
GET https://storage.api.cloud.yandex.net/storage/v1/buckets/{name}:getHttpsConfig

Path parameters
Field

Description

name

string

Required field. Name of the bucket to return the HTTPS configuration for.

Response
HTTP Code: 200 - OK

{
  "name": "string",
  "sourceType": "string",
  "issuer": "string",
  "subject": "string",
  "dnsNames": [
    "string"
  ],
  "notBefore": "string",
  "notAfter": "string",
  "certificateId": "string"
}

A resource for HTTPS configuration of a bucket.

Field

Description

name

string

Name of the bucket.

sourceType

enum (SourceType)

Type of TLS certificate source.

SOURCE_TYPE_UNSPECIFIED
SOURCE_TYPE_SELF_MANAGED: Your certificate, uploaded directly.
SOURCE_TYPE_MANAGED_BY_CERTIFICATE_MANAGER: Certificate managed by Certificate Manager.
issuer

string

Issuer of the TLS certificate.

subject

string

Subject of the TLS certificate.

dnsNames[]

string

List of DNS names of the TLS certificate (Subject Alternative Name field).

notBefore

string (date-time)

Start of the TLS certificate validity period (Not Before field).

String in RFC3339 text format. The range of possible values is from
0001-01-01T00:00:00Z to 9999-12-31T23:59:59.999999999Z, i.e. from 0 to 9 digits for fractions of a second.

To work with values in this field, use the APIs described in the
Protocol Buffers reference.
In some languages, built-in datetime utilities do not support nanosecond precision (9 digits).

notAfter

string (date-time)

End of the TLS certificate validity period (Not After field)

String in RFC3339 text format. The range of possible values is from
0001-01-01T00:00:00Z to 9999-12-31T23:59:59.999999999Z, i.e. from 0 to 9 digits for fractions of a second.

To work with values in this field, use the APIs described in the
Protocol Buffers reference.
In some languages, built-in datetime utilities do not support nanosecond precision (9 digits).

certificateId

string

ID of the TLS certificate in Certificate Manager.

To get information about the certificate from Certificate Manager, make a
yandex.cloud.certificatemanager.v1.CertificateService.Get request.