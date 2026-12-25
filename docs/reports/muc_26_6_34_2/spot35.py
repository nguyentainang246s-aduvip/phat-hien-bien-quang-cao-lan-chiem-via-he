"""Additional 8 Hz sensitivity checks via the same isolated CLI runner."""
import monitor35 as mon
from unittest.mock import patch

if __name__=="__main__":
    selections=[("match90","B_11n/8/video_test3"),("match90","B_26n/8/videotest5"),
                ("match90","B_11n/8/S03")]
    def write(path,rows):
        csvwrite(mon.HERE/"extra8.csv",rows)
    def export(path,data):
        mon.v.save(mon.HERE/"extra8.json",dict(data,selection=mon.sha(mon.Path(__file__))))
    csvwrite=mon.scoring.csv_write
    with patch.object(mon,"tags",lambda s:selections),patch.object(mon,"save",export),patch.object(mon.scoring,"csv_write",write):
        mon.main()