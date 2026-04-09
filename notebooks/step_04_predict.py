from app.clustering import predict_cluster

test_events = [
    "Jul 11 10:15:30 combo sshd(pam_unix)[99999]: authentication failure; logname= uid=0 euid=0 tty=NODEVssh ruser= rhost=192.168.1.10 user=root",
    "Jul 11 10:16:00 combo sshd(pam_unix)[88888]: check pass; user unknown",
    "Jul 11 10:17:00 combo logrotate: ALERT exited abnormally with [1]",
    "Jul 11 10:18:00 combo su(pam_unix)[77777]: session opened for user cyrus by (uid=0)",
    "Jul 11 10:19:00 combo ftpd[66666]: connection from 10.0.0.5 (example.org) at Mon Jul 11 10:19:00 2005",
]

for event in test_events:
    result = predict_cluster(event)
    print("=" * 100)
    print("RAW EVENT:   ", event)
    print("CLUSTER ID:  ", result["cluster_id"])
    print("CLUSTER TEXT:", result["cluster_text"])
    print("EXAMPLES:")
    for ex in result["examples"]:
        print(" -", ex)