import getpass
import re
import datetime
import os
import json
import copy


def parselog(file):
    LOG_FORMAT_RE = '^(\S+\s\S+) \| (\S+) \| (.+) : \[(\S+)\] (.*)'
    data = {'savings': [], 'logger': []}
    errorMsg = ''
    user = os.path.splitext(os.path.basename(file))[0]
    for line in open(file).readlines():
        if re.search(LOG_FORMAT_RE, line):
            reSearchOBJ = re.search(LOG_FORMAT_RE, line)
            timestamp = datetime.datetime.strptime(reSearchOBJ.group(1), '%Y-%m-%d %H:%M:%S')
            level = reSearchOBJ.group(2)
            module = os.path.basename(os.path.dirname(reSearchOBJ.group(3))).title()
            message = reSearchOBJ.group(5)
            if errorMsg:
                data['logger'].append([timestamp, user, 'ERROR', module, errorMsg])
                errorMsg = ''
            if level == 'SAVINGS':
                if message.isdigit():
                    data['savings'].append([timestamp, user, module, int(message)])
            elif level == 'ERROR':
                errorMsg = message + '\n'
            else:
                data['logger'].append([timestamp, user, level, module, message])
        else:
            if errorMsg:
                errorMsg += line
    return (data)


def xltable(workbook, data, worksheet=None, index=None, rowIdx=0, colIdx=0):
    _rowIdx = copy.copy(rowIdx)
    _colIdx = copy.copy(colIdx)

    if not data:
        return

    if not worksheet:
        worksheet = workbook.add_worksheet()

    if index:
        idx = 0
        indexedData = {}
        for key, value in data.items():
            idx += 1
            indexedData[idx] = {}
            indexedData[idx][index] = key
            indexedData[idx].update(value)
        data = indexedData

    headerList = [{'header': '#', 'header_format': workbook.fth}]
    _rowIdx += 1
    _colIdx += 1

    for key1, value1 in data.items():
        rowList = []
        rowList.append(key1)
        for key2, value2 in value1.items():
            headerList.append({'header': key2, 'header_format': workbook.fth})
            _colIdx += 1
            if isinstance(value2, list):
                value2 = '\n'.join(value2)
            elif isinstance(value2, dict):
                value2 = json.dumps(value2)
            rowList.append(str(value2))
        rowIdx += 1
        worksheet.write_row(rowIdx, colIdx, rowList, workbook.ft)

    worksheet.add_table(rowIdx, colIdx, _rowIdx - 1, _colIdx - 1, {'columns': headerList, 'style': None})


from paramiko import SSHClient, AutoAddPolicy
from scp import SCPClient


class SCP(SSHClient):

    def __init__(self, hostname, username, password):
        super().__init__()
        self.set_missing_host_key_policy(AutoAddPolicy)
        self.connect(hostname=hostname, username=username, password=password)

    def getSCPClient(self):
        return (SCPClient(self.get_transport()))

    def put(self, local, remote):
        self.getSCPClient().put(local, remote, recursive=os.path.isdir(local))

    def get(self, local, remote):
        try:
            self.getSCPClient().get(remote, local)
        except Exception as error:
            if 'not a regular file' in str(error):
                self.getSCPClient().get(remote, local, recursive=True)

    def transfer(self, local, remote, direction):
        self.get(local, remote) if direction == 'get' else self.put(local, remote)
